"""Bindings, the sweep and proofs, run end to end under GnuCOBOL."""

from __future__ import annotations

import shutil
from decimal import Decimal as D
from pathlib import Path

import pytest

from cobol_archaeologist import cobc, prove, sweep
from cobol_archaeologist.bind import Binding, Interface, inputs_from_json
from cobol_archaeologist.rules import rule

ROOT = Path(__file__).resolve().parents[1]
BINDINGS = ROOT / "data" / "feasibility" / "bindings"
SEED = ROOT / "data" / "programs" / "seed"
needs_cobc = pytest.mark.skipif(shutil.which("cobc") is None, reason="cobc not on PATH")


@pytest.fixture(autouse=True)
def _private_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(cobc, "CACHE_DIR", tmp_path / "cache")


def test_constants_skip_levels_pictures_and_paragraph_names():
    source = (SEED / "CLOSPEN1.cbl").read_text()
    found = sweep.constants(source)
    assert {D(500), D(7)} <= found
    assert D(1000) not in found and D(2000) not in found  # paragraph names
    assert D(5) not in found  # level numbers and PIC S9(5)


def test_sweep_varies_only_bound_inputs():
    r = rule("late-charge")
    xs = sweep.inputs(
        r, (SEED / "LATEFEE2.cbl").read_text(), {"days_past_due", "outstanding"}
    )
    assert {x["days_past_due"] for x in xs} >= {3, 4}
    assert all(r.valid(x) for x in xs)
    probe_totals = {x["total_due"] for x in r.probes()}
    assert {x["total_due"] for x in xs} <= probe_totals


def test_binding_lines_and_outputs():
    b = Binding.load(BINDINGS / "OVRLIM1.json")
    iface = Interface(b, b.program.read_text(), [SEED])
    x = {"projected_balance": D(101), "credit_limit": D(100), "consent": True}
    assert iface.lines(x) == ["101", "100", "Y", "N"]
    assert iface.outputs("POSTED: Y\n") == {"posted": True}
    assert iface.outputs("POSTED: ?\n") == {"posted": "unmapped:?"}
    with pytest.raises(ValueError):
        iface.lines({**x, "credit_limit": D("100.5")})  # PIC 9(7) has no decimals


def test_inputs_from_json_types_values():
    r = rule("grievance-ombudsman")
    [x] = inputs_from_json(
        r, [{"complaint_date": "2027-01-31", "check_date": "2027-03-03"}]
    )
    assert (x["check_date"] - x["complaint_date"]).days == 31


@needs_cobc
def test_conformant_program_gives_no_finding():
    b = Binding.load(BINDINGS / "REFADJ1.json")
    r = rule(b.rule)
    result = prove.check(b, sweep.inputs(r, b.program.read_text(), b.bound_inputs()))
    assert result.runs > 100 and result.findings == []


@needs_cobc
def test_planted_constant_change_is_proven_with_its_boundary_pair(tmp_path):
    b = Binding.load(BINDINGS / "CLSRUN7.json")
    mutant = tmp_path / "CLSRUN7.cbl"
    mutant.write_text(
        b.program.read_text().replace("WS-CLOSE-DAYS > 7", "WS-CLOSE-DAYS > 9")
    )
    r = rule(b.rule)
    result = prove.check(
        b, sweep.inputs(r, mutant.read_text(), b.bound_inputs()), program=mutant
    )
    [finding] = result.findings
    assert finding.kind == "outcome"
    assert finding.inputs["elapsed_days"] == 8 and finding.outputs["penalty"] == 0
    assert finding.neighbour["inputs"]["elapsed_days"] == 7
    assert finding.flags == cobc.FLAGS


@needs_cobc
def test_old_threshold_is_drift_now_and_conformant_then():
    b = Binding.load(BINDINGS / "BOIDENT1.json")
    old = SEED / "BOIDENT1.cbl"  # still at 15%
    for effective, expected in ((None, 1), ("2023-10-16", 0)):
        b.effective = effective
        r = rule(b.rule, effective)
        xs = sweep.inputs(r, old.read_text(), b.bound_inputs())
        assert len(prove.check(b, xs, program=old).findings) == expected


@needs_cobc
def test_charge_on_the_wrong_base_is_an_invariance_break():
    b = Binding.load(BINDINGS / "LATEFEE1.json")
    r = rule(b.rule)
    result = prove.check(b, sweep.inputs(r, b.program.read_text(), b.bound_inputs()))
    assert {f.kind for f in result.findings} == {"outcome", "invariance"}
