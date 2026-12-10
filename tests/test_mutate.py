"""Mutation operators: sites, edits that compile, benign edits that change
nothing, deduplication and change events."""

from __future__ import annotations

import shutil
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from cobol_archaeologist import cobc, mutate
from cobol_archaeologist.mutate import BENIGN, DRIFT, EVENTS, Mutant, Source
from cobol_archaeologist.static import Analysis

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "mutate"
PROGRAM = FIXTURES / "MUT.cbl"
SEED = Path(__file__).resolve().parents[1] / "data" / "programs" / "seed"
needs_cobc = pytest.mark.skipif(shutil.which("cobc") is None, reason="cobc not on PATH")

INPUTS = [
    ["0010", "0250.00", "PSP", "020"],
    ["0007", "0099.99", "DLC", "049"],
    ["0008", "0000.00", "XXX", "050"],
    ["0000", "0100.00", "VTR", "000"],
    ["0030", "1234.56", "ABC", "075"],
]


@pytest.fixture(scope="module")
def src():
    return Source.read(PROGRAM)


def _notes(found: list[Mutant], operator: str) -> list[str]:
    return [m.note for m in found if m.operator == operator]


def test_every_drift_operator_has_sites(src):
    found = mutate.mutants(src, DRIFT)
    counts = Counter(m.operator for m in found)
    assert set(counts) == set(DRIFT) - {"FLAG"} | {"FLAG"}
    # > becomes >= or <; >= becomes > or <=; = and NOT = swap.
    assert {
        "> -> >=",
        "> -> <",
        ">= -> >",
        ">= -> <=",
        "= -> NOT =",
        "NOT = -> =",
    } <= set(_notes(found, "ROR"))
    assert {"AND -> OR", "OR -> AND"} == set(_notes(found, "LOR"))
    assert {"+ -> -", "- -> +", "* -> /", "/ -> *"} == set(_notes(found, "AOR"))
    assert {"0 -> 1", "49 -> 50", "49 -> 48"} == set(_notes(found, "THRU"))
    assert {"drop 'PSP'", "drop 'DLC'", "drop 'VTR'"} == set(_notes(found, "VTE"))
    assert "WS-RUN-FLAG 'Y' -> 'N'" in _notes(found, "FLAG")
    assert {"7 -> 8", "7 -> 6", "1.50 -> 1.51", "1.50 -> 1.49", "500 -> 501"} <= set(
        _notes(found, "CR")
    )
    # Each statement can be deleted; DISPLAY and ACCEPT are not statements SDL
    # removes, and a CONTINUE does not become a CONTINUE.
    assert counts["SDL"] == 6
    assert counts["NEG"] == 5  # 2 IFs, 2 WHENs, 1 UNTIL


def test_edits_keep_lines_and_columns(src):
    for m in mutate.mutants(src, DRIFT):
        after = mutate.apply(src.text, m)
        assert len(after.splitlines()) == len(src.lines), m
        assert all(len(line.rstrip()) <= 72 for line in after.splitlines()), m


def test_an_edit_past_column_72_is_skipped():
    line = "           IF WS-DAYS > WS-LIMIT AND WS-AMOUNT NOT = 0 AND WS-DAYS < 999"
    assert len(line) == 72
    text = PROGRAM.read_text().replace(
        "           IF WS-DAYS > WS-LIMIT AND WS-AMOUNT NOT = 0\n", line + "\n"
    )
    src = Source(text, "MUT.cbl")
    row = text.splitlines().index(line)
    assert all(m.line != row + 1 for m in mutate.neg(src) if m is not None)
    assert any(m.line == row + 1 for m in mutate.ror(src) if m is not None)


def test_apply_checks_what_it_edits(src):
    m = next(m for m in mutate.ror(src) if m is not None and "WS-LIMIT AND" in m.before)
    with pytest.raises(ValueError):
        mutate.apply(src.text.replace("WS-LIMIT AND", "WS-LIMIT  AND"), m)


def test_dedupe_drops_copies_and_no_ops(src):
    m = next(m for m in mutate.cr(src) if m is not None)
    same_as_base = Mutant("CR", m.file, m.line, m.end, m.before, m.before.lower())
    assert mutate.dedupe(src, [m, m, same_as_base]) == [m]


def test_copybook_value_lists_and_constants():
    book = Source.read(FIXTURES / "MUTLIST.cpy")
    assert book.copybook
    found = mutate.mutants(book, DRIFT)
    assert {"drop 'PSP'", "drop 'DLC'", "drop 'ADH'", "drop 'VTR'"} == set(
        _notes(found, "VTE")
    )
    assert {"5000 -> 5001", "5000 -> 4999"} == set(_notes(found, "CR"))
    dropped = next(m for m in found if m.note == "drop 'ADH'")
    assert "VALUES 'PSP' 'DLC' 'VTR'." in mutate.apply(book.text, dropped)


def test_flag_only_on_constants(src):
    assert _notes(list(filter(None, mutate.flag(src, {"WS-OTHER"}))), "FLAG") == []
    assert _notes(list(filter(None, mutate.flag(src, {"WS-RUN-FLAG"}))), "FLAG")


def test_change_event_puts_back_the_old_value():
    [bo] = [e for e in EVENTS if e.rule == "bo-partnership"]
    found = [m for m in mutate.event(Source.read(SEED / "BOIDENT2.cbl"), bo) if m]
    assert [m.note for m in found] == [
        "bo-partnership before 2023-10-17: 10.00 -> 15.00"
    ]
    assert {e.rule for e in EVENTS} >= {"bo-partnership", "ckycr-update", "ovd-list"}


def test_mutant_in_dead_code_is_unobservable(src):
    flag_off = next(m for m in mutate.flag(src) if m is not None)
    with tempfile.TemporaryDirectory() as tmp:
        off = Path(tmp) / "MUT.cbl"
        off.write_text(mutate.apply(src.text, flag_off))
        dead = Analysis(off)
        later = Source.read(off)
        inside = [
            m for m in mutate.cr(later) if m is not None and m.note == "500 -> 501"
        ]
        assert mutate.unobservable(dead, inside[0]) == "in code that never runs"
    assert mutate.unobservable(Analysis(PROGRAM), inside[0]) is None


def _run(path: Path):
    build = cobc.compile_program(path)
    assert build.ok, build.messages
    return lambda lines: cobc.run(build, lines=lines).stdout


@needs_cobc
def test_mutants_compile_and_benign_edits_change_nothing(src):
    base = _run(PROGRAM)
    drift = mutate.mutants(src, DRIFT)
    benign = mutate.mutants(src, BENIGN)
    assert set(Counter(m.operator for m in benign)) == set(BENIGN)
    with tempfile.TemporaryDirectory() as tmp:

        def check(m: Mutant) -> tuple[Mutant, list[str] | None]:
            path = Path(tmp) / m.id / "MUT.cbl"
            path.parent.mkdir()
            path.write_text(mutate.apply(src.text, m))
            return m, mutate.differs(base, _run(path), INPUTS)

        with ThreadPoolExecutor(max_workers=16) as pool:
            results = list(pool.map(check, drift + benign))
    for m, diff in results:
        if m.operator in BENIGN:
            assert diff is None, (m.operator, m.note, diff)
    observed = sum(1 for m, diff in results if m.operator in DRIFT and diff is not None)
    assert observed > len(drift) // 2


def test_operators_run_on_every_seed_source():
    """Every operator runs on every seed and temporal program and copybook,
    and every mutant applies within columns 72. Nothing is compiled or kept:
    mutants are generated for the benchmark only once detection is frozen."""
    root = SEED.parent
    paths = sorted(
        p
        for d in ("seed", "temporal")
        for p in (root / d).iterdir()
        if p.suffix.lower() in (".cbl", ".cpy")
    )
    counts: Counter = Counter()
    for path in paths:
        src = Source.read(path)
        for m in mutate.mutants(src, DRIFT) + mutate.mutants(src, BENIGN):
            mutate.apply(src.text, m)
            after, before = m.after.split("\n"), m.before.split("\n")
            if m.operator not in ("CMT", "CONT"):  # these add a line
                # Sequence numbers past column 72 stay with their lines.
                assert [a[72:] for a in after] == [b[72:] for b in before], m
            counts[m.operator] += 1
    assert set(counts) == set(DRIFT) | set(BENIGN), counts


def test_con_moves_one_place_of_a_value_used_on_several_lines(tmp_path, src):
    # 100 is used twice (an amount and a per cent divisor): equal values pair.
    hundred = [
        (31, "100 -> 101, its other 1 kept"),
        (31, "100 -> 99, its other 1 kept"),
        (48, "100 -> 101, its other 1 kept"),
        (48, "100 -> 99, its other 1 kept"),
    ]
    assert sorted(
        (m.line, m.note) for m in mutate.mutants(src, mutate.CONTRADICTION)
    ) == (hundred)
    text = PROGRAM.read_text().replace("WS-COUNT >= 3", "WS-COUNT >= 7")
    (tmp_path / "MUT.cbl").write_text(text)
    found = mutate.mutants(Source.read(tmp_path / "MUT.cbl"), mutate.CONTRADICTION)
    assert sorted((m.line, m.note) for m in found) == sorted(
        [
            (16, "7 -> 6, its other 1 kept"),
            (16, "7 -> 8, its other 1 kept"),
            (38, "7 -> 6, its other 1 kept"),
            (38, "7 -> 8, its other 1 kept"),
            *hundred,
        ]
    )
    assert not {m.id for m in found} & {m.id for m in mutate.mutants(src, DRIFT)}
