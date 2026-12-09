"""A8: Claude's inputs: their filter, coverage by traces and the statistics."""

from __future__ import annotations

import json
import shutil
from decimal import Decimal as D
from pathlib import Path

import pytest

from cobol_archaeologist import cobc, directed, prove
from cobol_archaeologist.bind import Binding
from cobol_archaeologist.rules import rule
from cobol_archaeologist.stats import mcnemar_exact

ROOT = Path(__file__).resolve().parents[1]
BINDINGS = ROOT / "data" / "bindings"
SEED = ROOT / "data" / "programs" / "seed"
needs_cobc = pytest.mark.skipif(shutil.which("cobc") is None, reason="cobc not on PATH")


@pytest.fixture(autouse=True)
def _private_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(cobc, "CACHE_DIR", tmp_path / "cache")


def test_mcnemar_exact():
    assert mcnemar_exact(0, 0) == 1.0
    assert mcnemar_exact(5, 0) == pytest.approx(2 / 32)
    assert mcnemar_exact(0, 6) == pytest.approx(2 / 64)
    assert mcnemar_exact(3, 3) == 1.0


def test_claude_inputs_are_dropped_not_repaired(tmp_path, monkeypatch):
    monkeypatch.setattr(directed, "INPUTS", tmp_path)
    r = rule("bo-partnership")
    rows = [
        {"capital_pct": "12.00", "profit_pct": "0"},
        {"capital_pct": "12.00"},  # an input missing
        {"capital_pct": "12.00", "profit_pct": "0", "extra": 1},  # one too many
        {"capital_pct": "twelve", "profit_pct": "0"},  # not a number
    ] + [{"capital_pct": str(i), "profit_pct": "0"} for i in range(20)]
    (tmp_path / "T6BO05.json").write_text(json.dumps(rows))
    got = directed.claude_inputs("T6BO05", r)
    assert len(got) == directed.PER_PROGRAM - 3  # only the first 15 count
    assert directed.claude_inputs("NOSUCH", r) == []


@needs_cobc
def test_coverage_counts_traced_statements():
    b = Binding.load(BINDINGS / "T6CL05.json")
    t = prove.target(b, SEED / "T6CL05.cbl", [SEED])
    runs = directed.statements(t)
    assert 26 not in runs  # ADD under a condition that is never true
    assert not any(text.startswith(("ELSE", "WHEN")) for text in runs.values())
    x = {"elapsed_days": 12, "weekend_days": 2, "holiday_days": 0}
    reached = directed.reached(t, [x])
    assert 31 not in reached and 29 in reached  # the penalty is never computed


@needs_cobc
def test_a_nested_if_sits_on_its_own_line():
    # ACTIVAT1: ELSE on line 25, the IF under it on 26, where the trace has it.
    b = Binding.load(BINDINGS / "ACTIVAT1.json")
    t = prove.target(b, SEED / "ACTIVAT1.cbl", [SEED])
    runs = directed.statements(t)
    assert 25 not in runs
    assert runs[26].startswith("IF WS-DAYS-SINCE-ISSUE")
    x = {
        "days_since_issue": 31,
        "activated": False,
        "consent_sought": False,
        "consent": False,
        "working_days_since_sought": 0,
        "renewed": False,
        "dues": D(0),
    }
    assert 26 in directed.reached(t, [x])


def test_dev_mutants_are_fixed_by_the_seed():
    a = directed.dev_mutants(["KYCSCHED1", "REFADJ2"])
    b = directed.dev_mutants(["KYCSCHED1", "REFADJ2"])
    assert [m.id for _, m in a] == [m.id for _, m in b]
    assert len(a) == 2 * directed.MUTANTS_PER_PROGRAM
    assert any(m.file == "WSCUTOFF.cpy" for _, m in a) or all(
        m.file == "REFADJ2.cbl" for name, m in a if name == "REFADJ2"
    )
