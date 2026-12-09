"""Every seed and temporal program compiles, with what it calls, and runs."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest

from cobol_archaeologist import cobc

PROGRAMS = Path(__file__).resolve().parents[1] / "data" / "programs"
ALL = sorted(p for d in ("seed", "temporal") for p in (PROGRAMS / d).glob("*.cbl"))
needs_cobc = pytest.mark.skipif(shutil.which("cobc") is None, reason="cobc not on PATH")


def _uses_files(path: Path) -> bool:
    return bool(
        re.search(r"^\s{7,}SELECT\s", path.read_text(errors="replace"), re.MULTILINE)
    )


@needs_cobc
@pytest.mark.parametrize("path", ALL, ids=[p.name for p in ALL])
def test_program_runs(path):
    build = cobc.compile_program(path, modules=cobc.callees(path))
    if not build.ok:
        assert cobc.is_subprogram(build) and cobc.syntax_ok(path), build.messages
        return
    if _uses_files(path):
        pytest.skip("needs its files: CardDemo copies, run by tests/test_corpus.py")
    run = cobc.run(build, lines=[""] * 12)
    assert not run.timed_out and run.exit_code == 0, run.stderr


def test_callers_link_the_programs_they_call():
    caller = PROGRAMS / "seed" / "TPCO06.cbl"
    assert [p.name for p in cobc.callees(caller)] == ["TPCO06R.cbl"]
    assert cobc.program_id(caller) == "TPCO06"
