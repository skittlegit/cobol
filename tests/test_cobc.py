"""The GnuCOBOL oracle: version, pinned flags, fixed clock, build cache, runs."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from cobol_archaeologist import cobc

FIXTURES = Path(__file__).parent / "fixtures" / "cobc"
needs_cobc = pytest.mark.skipif(shutil.which("cobc") is None, reason="cobc not on PATH")


@pytest.fixture(autouse=True)
def _private_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(cobc, "CACHE_DIR", tmp_path / "cache")


def _lines(run: cobc.Run) -> dict[str, str]:
    return dict(line.split("=", 1) for line in run.stdout.splitlines() if "=" in line)


def test_clock_must_be_full_timestamp():
    build = cobc.Build(ok=True, exe=Path("prog"), key="k", flags=cobc.FLAGS)
    with pytest.raises(ValueError, match="YYYYMMDDHHMMSS"):
        cobc.run(build, clock="20270401")


def test_flags_pin_ibm_truncation():
    assert cobc.FLAGS == ("-std=ibm", "-fbinary-truncate")


@needs_cobc
def test_version_of_record():
    assert cobc.version() == cobc.VERSION_OF_RECORD


@needs_cobc
def test_fixed_clock_reaches_accept_and_current_date():
    build = cobc.compile_program(FIXTURES / "CLK.cbl")
    assert build.ok, build.messages
    out = _lines(cobc.run(build, clock="20270401093015"))
    assert out["D8"] == "20270401"
    assert out["D6"] == "270401"
    assert out["T"].startswith("093015")  # hundredths stay live
    assert out["CD"].startswith("20270401093015")


@needs_cobc
def test_binary_fields_truncate_to_picture():
    # IBM's default TRUNC(STD): PIC 99 COMP holding 99, plus 1, is 00.
    build = cobc.compile_program(FIXTURES / "CLK.cbl")
    run = cobc.run(build)
    assert int(_lines(run)["B"]) == 0
    assert run.flags == cobc.FLAGS


@needs_cobc
def test_without_binary_truncate_the_overflow_is_kept():
    build = cobc.compile_program(FIXTURES / "CLK.cbl", flags=("-std=ibm",))
    assert int(_lines(cobc.run(build))["B"]) == 100


@needs_cobc
def test_input_lines_copybook_and_output_file():
    build = cobc.compile_program(FIXTURES / "ADDFILE.cbl")
    assert build.ok, build.messages
    run = cobc.run(build, lines=["0012", "0030"])
    assert _lines(run)["SUM"] == "00042"
    assert run.exit_code == 0
    assert run.files["SUM.DAT"].strip() == b"00042"


@needs_cobc
def test_build_is_cached_by_source_copybooks_and_flags(tmp_path):
    first = cobc.compile_program(FIXTURES / "ADDFILE.cbl")
    stamp = first.exe.stat().st_mtime_ns
    again = cobc.compile_program(FIXTURES / "ADDFILE.cbl")
    assert again.key == first.key and again.exe.stat().st_mtime_ns == stamp
    assert (
        cobc.compile_program(FIXTURES / "ADDFILE.cbl", flags=("-std=ibm",)).key
        != first.key
    )

    for name in ("ADDFILE.cbl", "ADDWS.cpy"):
        shutil.copy(FIXTURES / name, tmp_path / name)
    copy = tmp_path / "ADDWS.cpy"
    assert cobc.compile_program(tmp_path / "ADDFILE.cbl").key == first.key
    copy.write_text(copy.read_text().replace("9(5)", "9(6)"))
    assert cobc.compile_program(tmp_path / "ADDFILE.cbl").key != first.key


@needs_cobc
def test_compile_failure_is_reported_not_raised(tmp_path):
    bad = tmp_path / "BAD.cbl"
    bad.write_text(
        "       IDENTIFICATION DIVISION.\n       PROGRAM-ID. BAD.\n       PROCEDURE DIVISION.\n           MOVE NOWHERE TO NOTHING.\n"
    )
    build = cobc.compile_program(bad)
    assert not build.ok and "error" in build.messages
    with pytest.raises(ValueError):
        cobc.run(build)


@needs_cobc
def test_subprogram_is_recognised_and_checked_as_a_module(tmp_path):
    sub = tmp_path / "SUB.cbl"
    sub.write_text(
        "       IDENTIFICATION DIVISION.\n"
        "       PROGRAM-ID. SUB.\n"
        "       DATA DIVISION.\n"
        "       LINKAGE SECTION.\n"
        "       01  LK-N                 PIC 9(4).\n"
        "       PROCEDURE DIVISION USING LK-N.\n"
        "           ADD 1 TO LK-N\n"
        "           GOBACK.\n"
    )
    build = cobc.compile_program(sub)
    assert cobc.is_subprogram(build)
    assert cobc.syntax_ok(sub)


def test_trace_parses_paragraphs_statements_and_copybook_lines():
    text = (
        "Source: '/x/TRC.cbl'\n"
        "Program-Id:  TRC\n"
        "Program-Id:  TRC             Entry: TRC                             Line:      8\n"
        "Program-Id:  TRC         Paragraph: 1000-MAIN                       Line:      8\n"
        "Program-Id:  TRC                    ACCEPT                          Line:      9\n"
        "Program-Id:  TRC                    STOP RUN                        Line:     16\n"
        "Source: '/x/TRCP.cpy'\n"
        "Program-Id:  TRC                    MOVE                            Line:      1\n"
    )
    steps = cobc.parse_trace(text)
    assert [s.statement for s in steps] == [
        "Entry",
        "Paragraph",
        "ACCEPT",
        "STOP RUN",
        "MOVE",
    ]
    assert steps[1] == cobc.Step("TRC", "Paragraph", "1000-MAIN", "TRC.CBL", 8)
    assert steps[2] == cobc.Step("TRC", "ACCEPT", "", "TRC.CBL", 9)
    assert (steps[-1].file, steps[-1].line) == ("TRCP.CPY", 1)


@needs_cobc
def test_traced_run_reports_the_path_taken():
    plain = cobc.compile_program(FIXTURES / "TRC.cbl")
    traced = cobc.compile_program(FIXTURES / "TRC.cbl", trace=True)
    assert traced.ok, traced.messages
    assert traced.key != plain.key and cobc.TRACE_FLAG in traced.flags
    high = cobc.run(traced, lines=["11"])
    low = cobc.run(traced, lines=["10"])
    assert "OUT=HIGH" in high.stdout and "OUT=LOW" in low.stdout
    assert high.paragraphs() == ["1000-MAIN", "2000-HIGH"]
    assert low.paragraphs() == ["1000-MAIN", "3000-LOW"]
    assert ("TRCP.CPY", 1) in high.reached() and ("TRCP.CPY", 1) not in low.reached()
    assert ("TRC.CBL", 20) in low.reached()
    assert cobc.run(plain, lines=["11"]).trace is None


@needs_cobc
def test_parm_driver_passes_a_halfword_length_and_text(tmp_path):
    callee = tmp_path / "PARMPRG.cbl"
    callee.write_text(
        "       IDENTIFICATION DIVISION.\n       PROGRAM-ID. PARMPRG.\n       DATA DIVISION.\n       LINKAGE SECTION.\n       01  LK-PARM.\n           05  LK-LEN            PIC S9(4) COMP.\n           05  LK-TEXT           PIC X(10).\n       PROCEDURE DIVISION USING LK-PARM.\n           DISPLAY 'LEN=' LK-LEN\n           DISPLAY 'TEXT=' LK-TEXT(1:LK-LEN)\n           GOBACK.\n"
    )
    build = cobc.compile_program(cobc.parm_driver(callee), modules=[callee])
    assert build.ok, build.messages
    out = _lines(cobc.run(build, lines=["2022-07-21"]))
    assert int(out["LEN"]) == 10 and out["TEXT"] == "2022-07-21"
