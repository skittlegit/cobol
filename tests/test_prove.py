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
BINDINGS = ROOT / "data" / "bindings"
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

    def working(x):
        return x["elapsed_days"] - x["weekend_days"] - x["holiday_days"]

    # The program reads working days; the first failing one is day 8 of a
    # real calendar run, where any penalty is due, and it pays nothing.
    assert working(finding.inputs) == 8 and finding.outputs["penalty"] == 0
    assert working(finding.neighbour["inputs"]) == 7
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


def _contain_binding(**extra) -> Binding:
    return Binding(
        program=ROOT / "tests" / "fixtures" / "cobc" / "CONTAIN.cbl",
        rule="unsolicited-penalty",
        accept=[{"field": "WS-CHARGES", "input": "charges"}],
        display={
            "penalty": {"label": "PENALTY: ", "field": "WS-PEN-OUT"},
            "reversed": {"label": "REVERSED: ", "field": "WS-CHARGES"},
        },
        **extra,
    )


@needs_cobc
def test_refused_inputs_are_not_judged():
    xs = [{"charges": D("950.00")}]
    assert prove.check(_contain_binding(), xs).findings  # penalty 0 on a refusal
    result = prove.check(_contain_binding(rejects=["REJECT"]), xs)
    assert not result.findings and result.rejected == 1


@needs_cobc
def test_a_run_that_skips_the_governing_paragraph_is_not_proven():
    b = _contain_binding(paragraph="2000-PENALTY")
    skipped = prove.check(b, [{"charges": D(12)}]).findings
    assert len(skipped) == 1 and skipped[0].reached is False and not skipped[0].proven
    truncated = prove.check(b, [{"charges": D("600.00")}]).findings
    assert truncated[0].reached is True and truncated[0].proven


@needs_cobc
def test_a_skipped_paragraph_the_previous_version_ran_is_a_bypass(tmp_path):
    b = _contain_binding(paragraph="2000-PENALTY")
    source = b.program.read_text()
    skip = "           IF WS-CHARGES = 12\n              GO TO 9000-END\n           END-IF\n"
    assert skip in source
    old = tmp_path / "CONTAIN.cbl"
    old.write_text(source.replace(skip, ""))  # the version before the skip
    now = prove.target(b)
    obs, _ = prove.observe(now.build, now.interface, now.rule, [{"charges": D(12)}])
    (f,) = prove.judge(now, obs, previous=prove.target(b, old)).findings
    assert f.reached is False and f.bypass and f.proven
    (g,) = prove.judge(now, obs, previous=now).findings  # it skips there too
    assert not g.bypass and not g.proven


@needs_cobc
def test_findings_record_truncation_sensitivity_and_build():
    (f,) = prove.check(_contain_binding(), [{"charges": D("600.00")}]).findings
    assert f.outputs["penalty"] == D("200.00")  # 1200.00 cut to 3 integer digits
    assert f.dialect == "holds"  # TRUNC(BIN) keeps 1200.00
    assert f.build and f.to_json()["build"] == f.build
    (g,) = prove.check(_contain_binding(), [{"charges": D(12)}]).findings
    assert g.dialect == "breaks"  # no penalty under either mode


@needs_cobc
def test_penalty_per_working_day_is_drift_once_it_is_per_calendar_day():
    # CLOSPEN1 pays Rs 500 per working day of delay: one reading of the 2022
    # "per day", but short of "per calendar day" (2024-03-07 on) whenever a
    # weekend falls after the seventh working day (A3).
    b = Binding.load(BINDINGS / "CLOSPEN1.json")
    for effective, expected in (("2023-06-01", 0), ("2024-03-07", 1), (None, 1)):
        b.effective = effective
        r = rule(b.rule, effective)
        xs = sweep.inputs(r, b.program.read_text(), b.bound_inputs())
        assert len(prove.check(b, xs).findings) == expected, effective


@needs_cobc
def test_a_finding_only_truncated_intermediates_make_is_not_proven(tmp_path):
    # GnuCOBOL 3.2's -std=ibm (arithmetic-osvs) computes 500 * (D - 7) as 0
    # into a PIC 9(7)V99; IBM and full-precision intermediates give 500 (A7).
    b = Binding.load(BINDINGS / "CLOSPEN5.json")
    source = (SEED / "CLOSPEN5.cbl").read_text()
    assert source.count("500 * WS-DELAY-DAYS") == 1
    program = tmp_path / "CLOSPEN5.cbl"
    program.write_text(
        source.replace("500 * WS-DELAY-DAYS", "500 * (WS-ELAPSED-DAYS - 7)")
    )
    x = {"elapsed_days": 12, "weekend_days": 2, "holiday_days": 0}
    (f,) = prove.check(b, [x], program=program, copybooks=[SEED]).findings
    assert f.outputs["penalty"] == D(0)
    assert f.arithmetic == "holds" and not f.proven
    plain = prove.check(b, [x], copybooks=[SEED])
    assert plain.findings == []  # the seed program pays 2500.00 either way


@needs_cobc
def test_called_programs_are_linked():
    b = Binding.load(BINDINGS / "TPPA02.json")
    check = prove.check(b, [{"capital_pct": D("15.01"), "profit_pct": D(0)}])
    assert check.abends == 0 and check.findings == []
    (o,) = check.observations
    assert o.outputs == {"is_bo": True}
