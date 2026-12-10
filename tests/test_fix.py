"""A11: patches and the patch gate."""

from __future__ import annotations

import json
import shutil
from decimal import Decimal as D

import pytest

from cobol_archaeologist import benchmark, cobc, fix, prove
from cobol_archaeologist.rules import rule

needs_cobc = pytest.mark.skipif(shutil.which("cobc") is None, reason="cobc not on PATH")


@pytest.fixture(autouse=True)
def _small(tmp_path, monkeypatch):
    monkeypatch.setattr(cobc, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(fix, "RANDOM", 60)


def test_every_known_defect_has_a_patch_but_cbact04c():
    patched = {p.stem for p in fix.patches()}
    assert set(benchmark.defective()) | {"CBTRN02C"} == patched | {"CBACT04C"}
    for p in fix.patches():
        patch = json.loads(p.read_text())
        assert patch["why"] and patch["edits"]
        for name in patch.get("add", []):
            assert (fix.FILES / name).exists()


def test_neighbours_vary_only_the_invariant_input_and_stay_valid():
    r = rule("late-charge")
    xs = [
        {"days_past_due": 5, "outstanding": D("100.00"), "total_due": D("150.00")},
        {"days_past_due": 1, "outstanding": D(0), "total_due": D("900.00")},
    ]
    ys = fix.neighbours(r, xs)
    assert ys and all(r.valid(y) for y in ys)
    assert {
        "days_past_due": 5,
        "outstanding": D("100.00"),
        "total_due": D("100.00"),
    } in ys
    assert all(
        {k: v for k, v in y.items() if k != "total_due"}
        in [{k: v for k, v in x.items() if k != "total_due"} for x in xs]
        for y in ys
    )


def test_variant_runs_marks_pairs_that_differ_on_an_invariant_input():
    r = rule("late-charge")

    def o(total, charge):
        x = {"days_past_due": 5, "outstanding": D("100.00"), "total_due": D(total)}
        return prove.Observation(x, [], {"charge": D(charge)})

    same = [o("100.00", "3.00"), o("150.00", "3.00")]
    assert fix.variant_runs(r, same) == set()
    differ = [o("100.00", "3.00"), o("150.00", "4.50")]
    assert len(fix.variant_runs(r, differ)) == 2


def _write(tmp_path, monkeypatch, name, edits):
    monkeypatch.setattr(fix, "OUT", tmp_path)
    (tmp_path / f"{name}.json").write_text(json.dumps({"why": "test", "edits": edits}))


@needs_cobc
def test_gate_passes_the_threshold_patch_and_catches_bad_ones(tmp_path, monkeypatch):
    line = "           05  WS-BO-THRESHOLD       PIC 9(3)V99 VALUE 15.00."
    edit = {"file": "BOIDENT1.cbl", "line": 18, "end": 18, "before": line}
    _write(
        tmp_path,
        monkeypatch,
        "BOIDENT1",
        [{**edit, "after": line.replace("15.00", "10.00")}],
    )
    good = fix.gate("BOIDENT1")
    assert good["pass"] and good["fixed"] == good["original fails"] > 0
    _write(
        tmp_path,
        monkeypatch,
        "BOIDENT1",
        [{**edit, "after": line.replace("15.00", "12.00")}],
    )
    short = fix.gate("BOIDENT1")
    assert not short["pass"] and short["patched breaks every reading"] > 0
    _write(
        tmp_path,
        monkeypatch,
        "BOIDENT1",
        [{**edit, "after": line.replace("15.00", "05.00")}],
    )
    wide = fix.gate("BOIDENT1")
    assert not wide["pass"] and wide["other outputs changed"] > 0
    _write(
        tmp_path, monkeypatch, "BOIDENT1", [{**edit, "before": "nope", "after": "x"}]
    )
    assert not fix.gate("BOIDENT1")["pass"]


@needs_cobc
def test_closure_patch_pays_the_calendar_day_penalty(tmp_path):
    patch = json.loads((fix.OUT / "CLOSPEN1.json").read_text())
    t = fix.patched("CLOSPEN1", patch, tmp_path)
    x = {"elapsed_days": 15, "weekend_days": 5, "holiday_days": 0, "outstanding": D(0)}
    obs, _ = prove.observe(t.build, t.interface, t.rule, [x])
    assert obs[0].outputs["penalty"] == 500 * 4  # least calendar delay is 4
    assert not t.rule.broken(obs[0].x, obs[0].outputs)
