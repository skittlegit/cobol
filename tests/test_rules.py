"""The rulebook: coverage of the clause records, versions, structure, properties."""

from __future__ import annotations

import datetime as dt
import itertools
import json
from decimal import Decimal as D
from pathlib import Path

import pytest

from cobol_archaeologist import rules
from cobol_archaeologist.packs import load, rule, run_file
from cobol_archaeologist.rules import (
    COUNTED,
    NOT_COUNTED,
    Rule,
    add_months,
    passed,
    passed_months,
    weekend_layout,
)

ROOT = Path(__file__).resolve().parents[1]
PACK = load("rbi")
ANCHOR, VERSIONS, RULES = PACK.anchor, PACK.versions, PACK.rules
NOT_EXECUTABLE = PACK.about["not_executable"]
KIT = {"rulekit": rules}
KIT["common"] = run_file(PACK.folder / "rules" / "common.py", KIT)
least_calendar_delay = run_file(
    PACK.rule_file("closure-penalty"), KIT
).least_calendar_delay
RECORDS = {r["record_id"]: r for r in PACK.clauses()}
ALL = [v for versions in VERSIONS.values() for v in versions]
IDS = [f"{v.id}@{v.effective}" for v in ALL]
STEP = {"int": 1, "amount": D("0.01"), "pct": D("0.01")}

# Words in a clause record that qualify what it requires. Each occurrence
# must be covered by a proviso of the rule.
QUALIFIERS = (
    "subject to",
    "provided",
    "absent",
    "only",
    "unless",
    "except",
    "whichever",
    "without",
    "if no",
    "not the",
)


def _required(r: Rule, x: dict) -> dict[str, dict[str, str]]:
    return {
        name: {o: a.text for o, a in reading(x).items()}
        for name, reading in r.readings.items()
    }


def _demands(r: Rule, x: dict) -> set[tuple]:
    """What the readings require, whatever they are called."""
    return {tuple(sorted(d.items())) for d in _required(r, x).values()}


def _valid_probes(r: Rule) -> list[dict]:
    return [x for x in r.probes() if r.valid(x)]


# ------------------------------------------------------------------ coverage


def test_every_clause_record_has_a_rule_or_a_reason():
    covered = {versions[0].record for versions in VERSIONS.values()}
    assert covered.isdisjoint(NOT_EXECUTABLE)
    assert covered | set(NOT_EXECUTABLE) == set(RECORDS)
    assert len(RECORDS) == 30


@pytest.mark.parametrize("r", ALL, ids=IDS)
def test_every_version_cites_its_paragraph(r):
    assert r.record in RECORDS
    assert "para" in r.cite or "sec" in r.cite


@pytest.mark.parametrize("rule_id", list(VERSIONS))
def test_versions_chain_without_gaps(rule_id):
    versions = VERSIONS[rule_id]
    assert [v.effective for v in versions] == sorted({v.effective for v in versions})
    for older, newer in itertools.pairwise(versions):
        day_before = dt.date.fromisoformat(newer.effective) - dt.timedelta(days=1)
        assert older.until == day_before.isoformat()
        # A binding written for one version must fit every other.
        assert older.inputs == newer.inputs and older.outputs == newer.outputs
    assert versions[-1].until is None
    first = dt.date.fromisoformat(versions[0].effective)
    with pytest.raises(LookupError):
        rule(rule_id, (first - dt.timedelta(days=1)).isoformat())


def test_default_is_the_anchor_version_and_primary():
    for rule_id, r in RULES.items():
        assert r.in_force(ANCHOR), rule_id
        assert r.source == "primary", rule_id
    assert rule("late-charge").cite.endswith("para 23(5)")
    assert rule("bo-partnership", "2023-10-16").effective == "2018-07-12"
    assert rule("bo-partnership", "2023-10-17").effective == "2023-10-17"


def test_only_the_unpinned_amendment_is_secondary():
    secondary = [f"{v.id}@{v.effective}" for v in ALL if v.source != "primary"]
    assert secondary == ["late-charge@2027-04-01"]
    assert rule("late-charge", "2027-04-01").source == "secondary"


# ----------------------------------------------------------------- structure


@pytest.mark.parametrize("r", ALL, ids=IDS)
def test_probes_are_valid_and_judgeable(r):
    probes = _valid_probes(r)
    assert probes
    names = {v.name for v in r.inputs}
    for x in probes:
        assert set(x) == names
        for reading in r.readings.values():
            assert set(reading(x)) <= set(r.outputs)


@pytest.mark.parametrize("r", ALL, ids=IDS)
def test_probes_sit_below_at_and_above_every_threshold(r):
    kinds = {v.name: v.kind for v in r.inputs}
    probes = _valid_probes(r)
    for var, marks in r.marks.items():
        seen = {x[var] for x in probes}
        step = STEP[kinds[var]]
        for mark in marks:
            assert {mark - step, mark, mark + step} <= seen, (var, mark)


@pytest.mark.parametrize("r", ALL, ids=IDS)
def test_every_qualifier_in_the_clause_maps_to_a_proviso(r):
    text = RECORDS[r.record]["clause"]["text"]
    lowered = text.lower()
    spans = []
    for phrase in r.provisos:
        start = text.find(phrase)
        assert start >= 0, f"proviso {phrase!r} is not in the clause text"
        spans.append(range(start, start + len(phrase)))
    for word in QUALIFIERS:
        at = lowered.find(word)
        while at >= 0:
            assert any(at in span for span in spans), f"{word!r} at {at} not covered"
            at = lowered.find(word, at + 1)


@pytest.mark.parametrize("r", ALL, ids=IDS)
def test_every_proviso_changes_what_is_required(r):
    probes = _valid_probes(r)
    for phrase, target in r.provisos.items():
        if target.startswith("omitted:") or target in r.invariant_to:
            continue  # an invariance is checked by pairs of runs, not readings
        if target.startswith("output "):
            out = target.removeprefix("output ")
            assert any(
                out in reading(x) for x in probes for reading in r.readings.values()
            ), phrase
            continue
        values = {str(x[target]): x[target] for x in probes}
        assert len(values) > 1, phrase
        flips = False
        for x in probes:
            for value in values.values():
                other = {**x, target: value}
                if (
                    other != x
                    and r.valid(other)
                    and _required(r, other) != _required(r, x)
                ):
                    flips = True
                    break
            if flips:
                break
        assert flips, f"{phrase!r} ({target}) never changes the requirement"


@pytest.mark.parametrize("r", ALL, ids=IDS)
def test_readings_differ_somewhere(r):
    names = list(r.readings)
    if len(names) < 2 or r.id == "closure-penalty":
        return  # closure-penalty 2022: per calendar and per working day agree on day counts
    probes = _valid_probes(r)
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            assert any(
                {o: v.text for o, v in r.readings[a](x).items()}
                != {o: v.text for o, v in r.readings[b](x).items()}
                for x in probes
            ), (a, b)


def test_bindings_use_only_their_rules_terms():
    for path in sorted((ROOT / "data" / "bindings").glob("*.json")):
        if not path.stem.isupper():  # unbound.json
            continue
        b = json.loads(path.read_text())
        r = rule(b["rule"], b.get("effective"))
        names = {v.name for v in r.inputs}
        lines = [
            *b.get("accept", []),
            *(
                line
                for spec in b.get("records", {}).values()
                for row in spec["rows"]
                for line in row.get("set", [])
            ),
        ]
        bound = {
            name
            for line in lines
            if "input" in line
            for name in [
                line["input"],
                *line.get("plus", []),
                *line.get("minus", []),
                *line.get("max", []),
                *([line["months_from"]] if "months_from" in line else []),
            ]
        }
        assumed = b.get("assume", {})
        assert bound | set(assumed) <= names, path.name
        assert {v["same_as"] for v in assumed.values() if "same_as" in v} <= names
        outputs = {*b.get("display", {}), *b.get("outputs", {})}
        assert outputs and outputs <= set(r.outputs), path.name


# ---------------------------------------------------------------- durations


def test_counting_readings():
    assert not passed(30, 30, NOT_COUNTED) and passed(31, 30, NOT_COUNTED)
    assert not passed(29, 30, COUNTED) and passed(30, 30, COUNTED)
    start = dt.date(2027, 1, 31)
    assert add_months(start, 1) == dt.date(2027, 2, 28)
    assert add_months(dt.date(2028, 1, 31), 1) == dt.date(2028, 2, 29)
    assert add_months(dt.date(2027, 11, 15), 2) == dt.date(2028, 1, 15)
    assert not passed_months(start, dt.date(2027, 2, 28), 1, NOT_COUNTED)
    assert passed_months(start, dt.date(2027, 3, 1), 1, NOT_COUNTED)
    assert passed_months(start, dt.date(2027, 2, 28), 1, COUNTED)


def test_a_period_once_run_out_stays_run_out():
    start = dt.date(2027, 1, 1)
    for counting in (NOT_COUNTED, COUNTED):
        for limit in (3, 7, 30):
            states = [passed(e, limit, counting) for e in range(60)]
            assert states == sorted(states)
        states = [
            passed_months(start, start + dt.timedelta(days=e), 1, counting)
            for e in range(60)
        ]
        assert states == sorted(states)


# ------------------------------------------------------------------- rules


def test_closure_penalty_is_a_floor_from_the_eighth_working_day():
    r = rule("closure-penalty")
    days = {
        "elapsed_days": 10,
        "weekend_days": 2,
        "holiday_days": 1,
        "outstanding": D(0),
    }
    assert not r.broken(days, {"penalty": D(0)})  # 7 working days
    days["elapsed_days"] = 11  # 8 working days
    assert r.breaks_every_reading(days, {"penalty": D(0)})
    assert not r.broken(days, {"penalty": D(500)})
    assert not r.broken(days, {"penalty": D(1500)})  # paying more is allowed
    assert not r.broken({**days, "outstanding": D("0.01")}, {"penalty": D(0)})


def test_closure_penalty_never_falls_with_more_delay():
    r = rule("closure-penalty")
    for start in range(7):  # one real run of days from each weekday
        for holiday in (0, 2):
            floors = []
            for elapsed in range(10, 40):
                x = {
                    "elapsed_days": elapsed,
                    "weekend_days": sum(weekend_layout(start, elapsed)),
                    "holiday_days": holiday,
                    "outstanding": D(0),
                }
                assert r.valid(x)
                allowed = r.readings["per calendar day"](x)["penalty"]
                floors.append(next(p for p in range(0, 20000, 500) if allowed(D(p))))
            assert floors == sorted(floors)


def test_closure_penalty_calendar_delay_is_the_least_the_counts_allow():
    # 15 days with 5 weekend days: the weekends cannot all fall before the
    # seventh working day, so the least calendar delay (4) exceeds the
    # working-day delay (3). A3's blind encoding found this.
    assert least_calendar_delay(15, 5, 0) == 4
    x = {"elapsed_days": 15, "weekend_days": 5, "holiday_days": 0, "outstanding": D(0)}
    assert rule("closure-penalty").breaks_every_reading(x, {"penalty": D(1500)})
    assert not rule("closure-penalty").broken(x, {"penalty": D(2000)})
    old = rule("closure-penalty", "2023-01-01")  # per day: working days too
    assert not old.breaks_every_reading(x, {"penalty": D(1500)})
    # Six days in a row always hold a Saturday or a Sunday.
    assert not old.valid({**x, "elapsed_days": 6, "weekend_days": 0})


def test_late_charge_needs_more_than_three_days_and_an_outstanding_amount():
    r = rule("late-charge")
    x = {"days_past_due": 2, "outstanding": D(100), "total_due": D(100)}
    assert r.breaks_every_reading(x, {"charge": D("2.50")})
    x["days_past_due"] = 3  # overdue from the due date's day-end: one reading
    assert r.broken(x, {"charge": D("2.50")})
    assert not r.breaks_every_reading(x, {"charge": D("2.50")})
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
    assert r.breaks_every_reading(
        {"credit_limit": D(900000), "refund": D("5000.01")}, {"consent_required": False}
    )
    assert not r.broken(
        {"credit_limit": D(900000), "refund": D(5000)}, {"consent_required": False}
    )


def test_refund_cutoff_rises_with_the_limit_up_to_5000():
    r = rule("refund-cutoff")
    cutoffs = []
    for limit in range(0, 1_200_000, 50_000):
        needs = r.readings["beyond the lower cut-off"]
        cutoff = next(
            c
            for c in range(6001)
            if needs({"credit_limit": D(limit), "refund": D(c + 1)})[
                "consent_required"
            ].text
            != "anything"
        )
        cutoffs.append(cutoff)
    assert cutoffs == sorted(cutoffs) and max(cutoffs) == 5000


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
    x = {"outstanding": D(1000), "payments": D(0), "refunds": D(0), "reversals": D(0)}
    assert not rule("interest-base").broken({**x, "rate_pct": D(2)}, {"interest": D(5)})
    assert not rule("sanctions-screening").broken(
        {"listed_on": "other-list"}, {"blocked": True}
    )


def test_grievance_day_30_depends_on_reading_day_31_does_not():
    r = rule("grievance-ombudsman")
    lodged = dt.date(2027, 1, 1)
    day30 = {"complaint_date": lodged, "check_date": lodged + dt.timedelta(30)}
    day31 = {"complaint_date": lodged, "check_date": lodged + dt.timedelta(31)}
    assert not r.breaks_every_reading(day30, {"eligible": False})
    assert r.broken(day30, {"eligible": False})  # one reading only
    assert r.breaks_every_reading(day31, {"eligible": False})


def test_kyc_periodic_due_once_the_whole_years_reach_the_interval():
    r = rule("kyc-periodic-updation")
    assert r.breaks_every_reading(
        {"risk": "high", "years_since_kyc": 2}, {"due": False}
    )
    assert not r.broken({"risk": "high", "years_since_kyc": 1}, {"due": False})
    assert not r.broken({"risk": "low", "years_since_kyc": 9}, {"due": True})


def test_over_limit_only_forbids_posting_without_consent():
    r = rule("over-limit-consent")
    over = {"projected_balance": D(101), "credit_limit": D(100), "consent": False}
    assert r.breaks_every_reading(over, {"posted": True})
    assert not r.broken({**over, "consent": True}, {"posted": True})
    assert not r.broken(over, {"posted": False})


def test_card_activation_consent_then_free_closure():
    r = rule("card-activation")
    x = {
        "days_since_issue": 31,
        "activated": False,
        "consent_sought": False,
        "consent": False,
        "working_days_since_sought": 0,
        "renewed": False,
        "dues": D(0),
    }
    assert r.breaks_every_reading(x, {"seek_consent": False})
    assert not r.breaks_every_reading(
        {**x, "days_since_issue": 30}, {"seek_consent": False}
    )
    assert not r.broken({**x, "activated": True}, {"seek_consent": False})
    sought = {**x, "consent_sought": True, "working_days_since_sought": 8}
    assert r.breaks_every_reading(sought, {"close": False})
    assert r.breaks_every_reading(sought, {"close": True, "closure_charge": D(100)})
    # A credit to the cardholder is no cost (A3).
    assert not r.broken(sought, {"close": True, "closure_charge": D("-0.01")})
    assert not r.broken({**sought, "consent": True}, {"close": False})
    assert not r.broken({**sought, "renewed": True, "dues": D(50)}, {"close": False})
    # Consent is sought only after 30 days, and working days since then are
    # at most calendar days (A7).
    assert r.valid({**sought, "days_since_issue": 38})
    assert not r.valid({**sought, "days_since_issue": 37})
    assert not r.valid({**sought, "days_since_issue": 0})


def test_dormant_closure_after_more_than_a_year():
    r = rule("dormant-closure")
    x = {
        "last_used": dt.date(2026, 3, 1),
        "check_date": dt.date(2027, 3, 2),
        "intimated": False,
        "days_since_intimation": 0,
        "reply": False,
        "dues": D(0),
    }
    # Para 20 gives no day for the intimation or for the closure (A25).
    assert not r.broken(x, {"intimate": False})
    assert r.breaks_every_reading(x, {"close": True})  # dormant, not told
    told = {
        **x,
        "check_date": dt.date(2027, 4, 5),
        "intimated": True,
        "days_since_intimation": 31,
    }
    assert not r.broken(told, {"close": False})
    assert not r.broken(told, {"close": True})
    # Inside the 30 days for a reply the card stays open.
    waiting = {**told, "days_since_intimation": 10}
    assert r.breaks_every_reading(waiting, {"close": True})
    # Whether an intimation counts that was sent before the card was dormant
    # depends on the reading (A3, A25): sent 2027-01-30, a month before.
    early = {**told, "check_date": dt.date(2027, 3, 2)}
    assert r.broken(early, {"close": True})
    assert not r.breaks_every_reading(early, {"close": True})
    # Even then the 30 days for a reply must have run.
    assert r.breaks_every_reading(
        {**early, "days_since_intimation": 10}, {"close": True}
    )
    # Closing a card that is not dormant is outside this clause.
    active = {**x, "check_date": dt.date(2026, 12, 1)}
    assert not r.broken(active, {"close": True})


def test_cic_update_runs_or_waits_while_a_dispute_is_open():
    r = rule("cic-update")
    late = {"days_since_settlement": 40, "dispute_open": False}
    assert r.breaks_every_reading(late, {"action": "within_sla"})
    assert r.breaks_every_reading(late, {"action": "hold"})
    # Not yet having sent it is no breach before day 30, whatever it is called.
    assert not r.broken({**late, "days_since_settlement": 20}, {"action": "hold"})
    # Para 36 may let the 30 days run during a dispute, or stop them (A25).
    disputed = {**late, "dispute_open": True}
    assert not r.broken(disputed, {"action": "sla_breached"})
    for action in ("hold", "within_sla"):
        assert r.broken(disputed, {"action": action})
        assert not r.breaks_every_reading(disputed, {"action": action})


def test_interest_is_capped_by_the_adjusted_outstanding():
    r = rule("interest-base")
    x = {
        "outstanding": D(10000),
        "payments": D(2000),
        "refunds": D(500),
        "reversals": D(0),
        "rate_pct": D(2),
    }
    assert not r.broken(x, {"interest": D(150)})
    assert r.breaks_every_reading(x, {"interest": D("150.01")})
    assert r.breaks_every_reading(x, {"interest": D(200)})  # on the unadjusted amount
    assert not r.broken({**x, "payments": D(20000)}, {"interest": D(0)})


def test_interest_ceiling_falls_as_credits_rise():
    r = rule("interest-base")
    ceilings = []
    for paid in range(0, 12000, 500):
        x = {
            "outstanding": D(10000),
            "payments": D(paid),
            "refunds": D(0),
            "reversals": D(0),
            "rate_pct": D("3.5"),
        }
        ceilings.append(D(r.readings["adjusted outstanding"](x)["interest"].text[3:]))
    assert ceilings == sorted(ceilings, reverse=True) and ceilings[-1] == 0


def test_no_capitalisation_is_an_invariance():
    r = rule("no-capitalisation")
    assert r.invariant_to == ("unpaid_charges",) and r.invariant_outputs == (
        "interest",
    )
    assert not r.broken({"balance": D(1), "unpaid_charges": D(1)}, {"interest": D(99)})


def test_charge_change_needs_a_month_of_notice():
    r = rule("charge-change-notice")
    notice = dt.date(2027, 2, 1)
    x = {
        "notice_date": notice,
        "change_date": dt.date(2027, 3, 1),
        "txn_date": dt.date(2027, 3, 1),
    }
    # 28 days: a calendar month in February, short of 30 days: one reading only.
    assert r.broken(x, {"new_charge": True})
    assert not r.breaks_every_reading(x, {"new_charge": True})
    early = {**x, "txn_date": dt.date(2027, 2, 27)}
    assert r.breaks_every_reading(early, {"new_charge": True})
    later = {**x, "change_date": dt.date(2027, 3, 5), "txn_date": dt.date(2027, 3, 5)}
    assert not r.broken(later, {"new_charge": True})


def test_interest_free_period_is_a_fortnight():
    r = rule("interest-free-period")
    s = dt.date(2027, 2, 20)
    assert not r.broken({"statement_date": s}, {"due_date": dt.date(2027, 3, 6)})
    assert r.broken({"statement_date": s}, {"due_date": dt.date(2027, 3, 5)})
    assert not r.breaks_every_reading(
        {"statement_date": s}, {"due_date": dt.date(2027, 3, 5)}
    )
    assert r.breaks_every_reading(
        {"statement_date": s}, {"due_date": dt.date(2027, 3, 4)}
    )
    assert r.breaks_every_reading(
        {"statement_date": s}, {"due_date": "unparsed:20271340"}
    )


def test_bill_dispute_and_ckycr_flag_overdue_items():
    r = rule("bill-dispute")
    a = dt.date(2027, 5, 1)
    x = {"complaint_date": a, "check_date": a + dt.timedelta(31), "explained": False}
    assert r.breaks_every_reading(x, {"overdue": False})
    assert not r.broken({**x, "explained": True}, {"overdue": False})
    c = rule("ckycr-update")
    y = {"received_date": a, "check_date": a + dt.timedelta(8), "uploaded": False}
    assert c.breaks_every_reading(y, {"overdue": False})
    assert not c.broken({**y, "uploaded": True}, {"overdue": False})


def test_total_amount_due_is_net_of_credits():
    r = rule("total-amount-due")
    assert not r.broken({"debits": D(100), "credits": D(30)}, {"tad": D(70)})
    assert r.breaks_every_reading({"debits": D(100), "credits": D(30)}, {"tad": D(100)})
    over = {"debits": D(100), "credits": D(130)}
    assert not r.breaks_every_reading(over, {"tad": D(0)})
    assert not r.breaks_every_reading(over, {"tad": D(-30)})


def test_ovd_list_and_deemed_documents():
    r = rule("ovd-list")
    assert r.breaks_every_reading({"document": "npr-letter"}, {"accepted": False})
    assert r.breaks_every_reading({"document": "pan-card"}, {"accepted": True})
    assert not r.broken({"document": "utility-bill"}, {"accepted": True})
    assert not r.broken({"document": "utility-bill"}, {"accepted": False})


def test_sanctions_both_lists_must_block():
    r = rule("sanctions-screening")
    assert r.breaks_every_reading(
        {"listed_on": "UNSC-Taliban-1988"}, {"blocked": False}
    )
    assert not r.broken({"listed_on": "none"}, {"blocked": False})


# ------------------------------------------------------------ version diffs

CHANGED = {
    "bo-partnership",
    "closure-penalty",
    "grievance-ombudsman",
    "ckycr-update",
    "ovd-list",
}


@pytest.mark.parametrize("rule_id", [k for k in VERSIONS if k not in CHANGED])
def test_versions_agree_where_the_clause_did_not_change(rule_id):
    versions = VERSIONS[rule_id]
    for older, newer in itertools.pairwise(versions):
        for x in _valid_probes(newer):
            assert _demands(older, x) == _demands(newer, x), x


def _differing(rule_id: str, a: str, b: str) -> list[dict]:
    old, new = rule(rule_id, a), rule(rule_id, b)
    return [x for x in _valid_probes(new) if _demands(old, x) != _demands(new, x)]


def test_bo_versions_differ_only_between_10_and_15_percent():
    diff = _differing("bo-partnership", "2023-10-16", "2023-10-17")
    assert diff
    for x in diff:
        assert any(D(10) < x[k] <= D(15) for k in ("capital_pct", "profit_pct"))
    assert not _differing("bo-partnership", "2023-10-17", ANCHOR)


def test_grievance_versions_differ_only_where_a_month_is_not_30_days():
    old, new = rule("grievance-ombudsman", "2023-01-01"), rule("grievance-ombudsman")
    diff = _differing("grievance-ombudsman", "2023-01-01", "2024-03-07")
    assert diff
    for x in diff:
        start = x["complaint_date"]
        assert (add_months(start, 1) - start).days != 30
    assert old.cite.endswith("26(c)") and new.cite.endswith("para 85")


def test_ckycr_had_no_deadline_before_the_2024_amendment():
    old = rule("ckycr-update", "2024-11-05")
    for x in _valid_probes(old):
        assert all(
            a.text == "anything" for r in old.readings.values() for a in r(x).values()
        )
    assert _differing("ckycr-update", "2024-11-05", "2024-11-06")


def test_ovd_versions_differ_only_on_aadhaar():
    diff = _differing("ovd-list", "2019-05-28", "2019-05-29")
    assert [x["document"] for x in diff] == ["aadhaar-possession-proof"]
    assert not _differing("ovd-list", "2019-05-29", ANCHOR)


def test_grievance_one_month_may_be_read_as_30_days():
    # Under the 2022 text "one month" ends on 28 February from 30 January as
    # a calendar month, but on 1 March as 30 days (A3), so 1 March is not a
    # breach of every reading.
    r = rule("grievance-ombudsman", "2023-01-01")
    x = {"complaint_date": dt.date(2026, 1, 30), "check_date": dt.date(2026, 3, 1)}
    assert r.broken(x, {"eligible": False})
    assert not r.breaks_every_reading(x, {"eligible": False})
    later = {**x, "check_date": dt.date(2026, 3, 2)}
    assert r.breaks_every_reading(later, {"eligible": False})


def test_late_charge_and_total_amount_due_allow_less():
    # A credit is not a charge levied, and a TAD below the net figure asks the
    # cardholder for less (A3).
    late = rule("late-charge")
    x = {"days_past_due": 0, "outstanding": D(0), "total_due": D(0)}
    assert not late.broken(x, {"charge": D("-0.01")})
    tad = rule("total-amount-due")
    assert not tad.broken({"debits": D(0), "credits": D(0)}, {"tad": D("-0.01")})
    y = {"debits": D(100), "credits": D(40)}
    assert tad.breaks_every_reading(y, {"tad": D(100)})
    assert not tad.broken(y, {"tad": D(60)})


# ------------------------------------------------------------------- A17


def test_ckycr_upload_overdue_after_ten_days():
    r = rule("ckycr-upload")
    opened = dt.date(2027, 1, 31)
    x = {"opened_date": opened, "uploaded": False}
    day10 = {**x, "check_date": opened + dt.timedelta(10)}
    day11 = {**x, "check_date": opened + dt.timedelta(11)}
    assert not r.breaks_every_reading(day10, {"overdue": False})
    assert r.broken(day10, {"overdue": False})
    assert r.breaks_every_reading(day11, {"overdue": False})
    assert not r.broken({**day11, "uploaded": True}, {"overdue": False})
    assert not r.broken({**x, "check_date": opened}, {"overdue": True})


def test_stale_instrument_counts_calendar_months():
    r = rule("stale-instrument")
    feb = dt.date(2027, 2, 1)  # three months to 2027-05-01: 89 days
    assert r.breaks_every_reading(
        {"instrument_date": feb, "presented_date": dt.date(2027, 5, 2)}, {"pay": True}
    )
    on = {"instrument_date": feb, "presented_date": dt.date(2027, 5, 1)}
    assert r.broken(on, {"pay": True}) and not r.breaks_every_reading(on, {"pay": True})
    nov = dt.date(2027, 11, 30)  # clamped to 2028-02-29
    assert not r.broken(
        {"instrument_date": nov, "presented_date": dt.date(2028, 2, 28)}, {"pay": True}
    )
    assert r.breaks_every_reading(
        {"instrument_date": nov, "presented_date": dt.date(2028, 3, 1)}, {"pay": True}
    )
    assert not r.broken(
        {"instrument_date": feb, "presented_date": dt.date(2027, 9, 1)}, {"pay": False}
    )
    assert rule("stale-instrument", "2018-07-12").cite.endswith("para 59")


def test_terms_change_needs_thirty_days_notice():
    r = rule("terms-change-notice")
    notice = dt.date(2027, 3, 1)

    def on(days):
        return {"notice_date": notice, "txn_date": notice + dt.timedelta(days)}

    assert r.breaks_every_reading(on(29), {"new_terms": True})
    assert r.broken(on(30), {"new_terms": True})
    assert not r.breaks_every_reading(on(30), {"new_terms": True})
    assert not r.broken(on(31), {"new_terms": True})
    assert not r.broken(on(0), {"new_terms": False})
    assert rule("terms-change-notice", "2022-07-01").cite.endswith("para 24(f)")


# ------------------------------------------------------------------- A19


def test_otp_balance_cap_sums_every_deposit_account():
    r = rule("otp-balance-cap")
    x = {"savings_balance": D(60000), "term_balance": D("40000.01"), "cdd_done": False}
    assert r.breaks_every_reading(x, {"ceased": False})
    assert not r.broken({**x, "term_balance": D(40000)}, {"ceased": False})
    assert not r.broken({**x, "cdd_done": True}, {"ceased": False})


def test_otp_credit_cap_counts_the_new_credit():
    r = rule("otp-credit-cap")
    assert r.breaks_every_reading(
        {"fy_credits": D(199000), "credit": D("1000.01")}, {"accepted": True}
    )
    assert not r.broken(
        {"fy_credits": D(199000), "credit": D(1000)}, {"accepted": True}
    )


def test_otp_one_year_closes_deposits_and_stops_debits():
    r = rule("otp-one-year")
    x = {
        "account": "deposit",
        "opened_date": dt.date(2027, 1, 15),
        "check_date": dt.date(2028, 1, 16),
        "cdd_done": False,
    }
    assert r.breaks_every_reading(x, {"close": False, "debits_allowed": True})
    b = {**x, "account": "borrowal"}
    assert r.breaks_every_reading(b, {"close": False, "debits_allowed": True})
    assert not r.broken(b, {"close": False, "debits_allowed": False})
    on = {**x, "check_date": dt.date(2028, 1, 15)}
    assert not r.breaks_every_reading(on, {"close": False})


def test_small_account_limits_and_the_government_proviso():
    r = rule("small-account-limits")
    x = {
        "txn": "credit",
        "amount": D(1000),
        "fy_credits": D(0),
        "month_withdrawals": D(0),
        "balance": D("49000.01"),
        "govt_credit": False,
    }
    assert r.breaks_every_reading(x, {"allowed": True})
    assert not r.broken({**x, "govt_credit": True}, {"allowed": True})
    w = {**x, "txn": "withdrawal", "balance": D(0), "month_withdrawals": D("9000.01")}
    assert r.breaks_every_reading(w, {"allowed": True})


def test_small_account_period_twelve_months_or_twenty_four_with_an_ovd():
    r = rule("small-account-period")
    o = dt.date(2027, 3, 10)

    def x(on, ovd=False):
        return {"opened_date": o, "check_date": on, "ovd_applied": ovd}

    assert r.breaks_every_reading(x(dt.date(2028, 3, 11)), {"operational": True})
    assert not r.broken(x(dt.date(2028, 3, 11), True), {"operational": True})
    # After 24 months the period ends, or the review decides (A25); without an
    # application the account ended at 12 and does not revive.
    late = x(dt.date(2029, 3, 11), True)
    assert r.broken(late, {"operational": True})
    assert not r.breaks_every_reading(late, {"operational": True})
    assert not r.broken(late, {"operational": False})
    assert r.breaks_every_reading(x(dt.date(2029, 3, 11)), {"operational": True})
    assert r.breaks_every_reading(x(dt.date(2027, 9, 1)), {"operational": False})
    covid = {"opened_date": dt.date(2018, 1, 1), "check_date": dt.date(2020, 5, 1)}
    assert not r.broken({**covid, "ovd_applied": False}, {"operational": True})


def test_low_risk_grace_is_the_later_of_a_year_and_30_june_2026():
    r = rule("low-risk-grace")
    x = {"risk": "low", "kyc_due_date": dt.date(2025, 1, 10), "kyc_updated": False}
    assert r.breaks_every_reading(
        {**x, "check_date": dt.date(2026, 6, 30)}, {"transactions_allowed": False}
    )
    assert not r.broken(
        {**x, "check_date": dt.date(2026, 7, 1)}, {"transactions_allowed": False}
    )
    late = {**x, "kyc_due_date": dt.date(2027, 3, 1)}
    assert r.breaks_every_reading(
        {**late, "check_date": dt.date(2028, 2, 28)}, {"transactions_allowed": False}
    )
    assert not r.broken(
        {**late, "risk": "medium", "check_date": dt.date(2027, 6, 1)},
        {"transactions_allowed": False},
    )
