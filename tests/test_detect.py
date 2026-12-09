"""A7: binding options, the binding census and drift classes from evidence."""

from __future__ import annotations

import datetime as dt
import json
import shutil
from decimal import Decimal as D
from pathlib import Path

import pytest

from cobol_archaeologist import cobc, detect
from cobol_archaeologist.bind import Binding, Interface
from cobol_archaeologist.rules import rule

ROOT = Path(__file__).resolve().parents[1]
BINDINGS = ROOT / "data" / "bindings"
SEED = ROOT / "data" / "programs" / "seed"
needs_cobc = pytest.mark.skipif(shutil.which("cobc") is None, reason="cobc not on PATH")


@pytest.fixture(autouse=True)
def _private_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(cobc, "CACHE_DIR", tmp_path / "cache")


def _interface(name: str) -> Interface:
    b = Binding.load(BINDINGS / f"{name}.json")
    program = detect.program_of(name)
    return Interface(b, program.read_text(), [program.parent, SEED])


def test_every_program_is_bound_or_has_a_reason():
    bound = {p.stem for p in detect.bindings()}
    unbound = json.loads((BINDINGS / "unbound.json").read_text())
    programs = {
        p.stem
        for d in ("seed", "temporal")
        for p in (ROOT / "data/programs" / d).glob("*.cbl")
    }
    assert bound | set(unbound) == programs
    assert not bound & set(unbound)
    assert all(why.strip() for why in unbound.values())


def test_largest_share_times_and_fixed_lines():
    x = {"capital_pct": D("10.01"), "profit_pct": D("12.50")}
    assert _interface("BOIDENT3").lines(x) == ["P", "12.5", "N"]
    assert _interface("QTP22").lines(x) == ["1001", "10000", "12.5", "N"]
    assert _interface("TPPA02").lines(x) == ["12.5", "N", "0", "N", "0", "N", "0", "N"]


def test_days_between_dates_working_days_and_an_added_offset():
    received, check = dt.date(2027, 1, 30), dt.date(2027, 2, 8)
    lines = _interface("KYCSY201").lines(
        {"received_date": received, "check_date": check}
    )
    assert lines == ["C000000001", "9"]
    x = {"elapsed_days": 20, "weekend_days": 6, "holiday_days": 1}
    assert _interface("BATCHCT2").lines(x) == ["Y", "6"]
    with pytest.raises(ValueError):  # a negative delay: WS-DELAY-DAYS is unsigned
        _interface("BATCHCT2").lines({**x, "elapsed_days": 9})


def test_whole_calendar_months():
    lines = _interface("T6R3C").lines
    for start, end, months in [
        ((2027, 1, 31), (2027, 2, 28), 0),
        ((2027, 1, 31), (2027, 3, 1), 1),
        ((2027, 3, 15), (2027, 4, 15), 1),
        ((2027, 3, 15), (2027, 4, 14), 0),
        ((2026, 12, 1), (2027, 2, 1), 2),
    ]:
        x = {"complaint_date": dt.date(*start), "check_date": dt.date(*end)}
        assert lines(x) == ["N", str(months)]


def test_an_input_assumed_equal_to_another():
    b = Binding.load(BINDINGS / "NOTICE1.json")
    r = rule("charge-change-notice")
    x = {
        "notice_date": dt.date(2027, 1, 1),
        "change_date": dt.date(2027, 2, 1),
        "txn_date": dt.date(2027, 1, 5),
    }
    assert b.complete(r, x)["txn_date"] == x["change_date"]
    assert _interface("NOTICE1").lines(x) == ["31"]


@needs_cobc
@pytest.mark.parametrize(
    ("name", "cls"),
    [
        ("CLOSPN5D", "D6"),  # the penalty module is switched off by a constant
        ("BOIDENT1", "D1"),  # holds 15 per cent, the mark before 2023-10-17
        ("T6BO02", "D2"),  # reads the profit share only
        ("T6CL05", "D6"),  # counts business days from a table never filled
        ("GRVAGE1", "D1"),  # one calendar month: the 2022 version's period
    ],
)
def test_classes_from_evidence(name, cls):
    result = detect.detect(BINDINGS / f"{name}.json")
    assert [f["class"] for f in result["findings"] if f["proven"]] == [cls], result


def test_results_cover_every_binding_and_classify_every_finding():
    results = json.loads((ROOT / "data" / "detect" / "results.json").read_text())
    names = [r["program"].rsplit("/", 1)[-1].removesuffix(".cbl") for r in results]
    assert names == [p.stem for p in detect.bindings()]
    for r in results:
        for f in r["findings"]:
            assert f["class"] in {"D1", "D2", "D3", "D4", "D5", "D6", "unclassified"}
            assert f["evidence"]
