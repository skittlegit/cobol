"""The A1 rules: what they require at their boundaries, their readings and versions."""

from __future__ import annotations

import datetime as dt
import json
from decimal import Decimal as D
from pathlib import Path

import pytest

from cobol_archaeologist.rules import RULES, rule

CLAUSES = Path(__file__).resolve().parents[1] / "data" / "regulations" / "clauses.jsonl"


def test_every_rule_cites_a_clause_record():
    records = {
        json.loads(line)["record_id"]
        for line in CLAUSES.read_text(encoding="utf-8").splitlines()
    }
    for r in RULES.values():
        assert r.record in records, r.id
        assert "para" in r.cite or "sec" in r.cite


@pytest.mark.parametrize("r", list(RULES.values()), ids=list(RULES))
def test_probes_are_valid_and_judgeable(r):
    probes = r.probes()
    assert probes
    for x in probes:
        if r.valid(x):
            for reading in r.readings.values():
                assert set(reading(x)) <= set(r.outputs)


def test_closure_penalty_is_a_floor_from_the_eighth_working_day():
    r = rule("closure-penalty")
    days = {"elapsed_days": 10, "weekend_days": 2, "holiday_days": 1}  # 7 working
    assert not r.broken(days, {"penalty": D(0)})
    days = {"elapsed_days": 11, "weekend_days": 2, "holiday_days": 1}  # 8 working
    assert r.breaks_every_reading(days, {"penalty": D(0)})
    assert not r.broken(days, {"penalty": D(500)})
    assert not r.broken(days, {"penalty": D(1500)})  # paying more is allowed


def test_late_charge_needs_more_than_three_days_and_an_outstanding_amount():
    r = rule("late-charge")
    x = {"days_past_due": 3, "outstanding": D(100), "total_due": D(100)}
    assert r.breaks_every_reading(x, {"charge": D("2.50")})
    x["days_past_due"] = 4
    assert not r.broken(x, {"charge": D("2.50")})
    x["outstanding"] = D(0)
    assert r.breaks_every_reading(x, {"charge": D("2.50")})
    assert r.invariant_to == ("total_due",)


def test_refund_cutoff_is_the_lower_of_one_percent_and_5000():
    r = rule("refund-cutoff")
    assert not r.broken(
        {"credit_limit": D(100000), "refund": D(1000)}, {"consent_required": False}
    )
    assert r.breaks_every_reading(
        {"credit_limit": D(100000), "refund": D("1000.01")}, {"consent_required": False}
    )
    assert not r.broken(
        {"credit_limit": D(900000), "refund": D("5000.01")}, {"consent_required": True}
    )


def test_bo_old_threshold_breaks_the_new_rule_but_not_the_reverse():
    new, old = rule("bo-partnership"), rule("bo-partnership", "2023-10-16")
    for pct in (D("9.99"), D(10), D("10.01"), D(15), D("15.01")):
        x = {"capital_pct": pct, "profit_pct": D(0)}
        written_for_old, written_for_new = {"is_bo": pct > 15}, {"is_bo": pct > 10}
        assert not new.broken(x, written_for_new)
        assert not old.broken(x, written_for_old)
        assert bool(new.broken(x, written_for_old)) == (D(10) < pct <= D(15))
        assert not old.broken(x, written_for_new)  # identifying more is allowed


def test_rules_allow_outcomes_kinder_than_required():
    assert not rule("refund-cutoff").broken(
        {"credit_limit": D(100000), "refund": D(10)}, {"consent_required": True}
    )
    assert not rule("unsolicited-penalty").broken(
        {"charges": D(10)}, {"penalty": D(30)}
    )
    assert not rule("kyc-periodic-updation").broken(
        {"risk": "low", "years_since_kyc": 1}, {"due": True}
    )


def test_grievance_day_30_depends_on_reading_day_31_does_not():
    r = rule("grievance-ombudsman")
    lodged = dt.date(2027, 1, 1)
    day30 = {"complaint_date": lodged, "check_date": lodged + dt.timedelta(30)}
    day31 = {"complaint_date": lodged, "check_date": lodged + dt.timedelta(31)}
    assert not r.breaks_every_reading(day30, {"eligible": False})
    assert r.broken(day30, {"eligible": False})  # one reading only
    assert r.breaks_every_reading(day31, {"eligible": False})


def test_kyc_periodic_mark_year_depends_on_reading():
    r = rule("kyc-periodic-updation")
    assert not r.breaks_every_reading(
        {"risk": "high", "years_since_kyc": 2}, {"due": False}
    )
    assert r.breaks_every_reading(
        {"risk": "high", "years_since_kyc": 3}, {"due": False}
    )
    assert not r.broken({"risk": "low", "years_since_kyc": 9}, {"due": True})


def test_over_limit_only_forbids_posting_without_consent():
    r = rule("over-limit-consent")
    over = {"projected_balance": D(101), "credit_limit": D(100), "consent": False}
    assert r.breaks_every_reading(over, {"posted": True})
    assert not r.broken({**over, "consent": True}, {"posted": True})
    assert not r.broken(over, {"posted": False})
