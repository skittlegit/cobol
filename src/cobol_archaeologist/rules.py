"""The rulebook: what each clause requires, computed, never asserted per finding.

A rule takes values for its inputs (in the regulation's terms, not the
program's) and says, for each reasonable reading of the clause, which outputs
are allowed. A rule constrains only what its clause requires or forbids: an
outcome more favourable to the customer than the clause demands (a larger
penalty paid, consent sought when not needed, an earlier review) is allowed.
A program breaks a rule on an input only when its output is outside what
every reading allows. ``invariant_to`` lists inputs the clause says an output
must not depend on; that is checked with a pair of runs.

Rules are built from five templates over typed clause values:

- **duration**: "within N days", "more than N days", "one month", "N years".
  :func:`passed` says whether a period has run out, under one of two
  counting readings: the start day not counted (a 30-day period ends on day
  30) or counted (it ends on day 29). Where a clause fixes the count itself
  (days past due run from the due date) only the first reading applies.
- **amount**: a floor or ceiling on an amount (a multiple of the charges, a
  penalty per day of delay, interest on an adjusted base).
- **cut-off**: a required outcome on one side of a threshold, possibly a
  formula (the lower of 1% of the limit and Rs 5000).
- **member set**: a required outcome for members of an enumerated set.
- **base**: an output that must not depend on an input (late charges on the
  outstanding amount, not the total due; no interest on unpaid charges).

Each rule has versions by effective date; :func:`rule` picks the version in
force on a date, and with no date the version in force on :data:`ANCHOR`,
the date of the 2025 Directions. A version read only in a secondary source
has ``source="secondary"`` and produces no proven findings.

``provisos`` maps every qualifying phrase in the clause record ("subject
to", "provided", "absent", ...) to the input that carries it, or to the
reason it is not encoded; ``tests/test_rules.py`` checks each one changes
what the rule requires.
"""

from __future__ import annotations

import calendar
import datetime as dt
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal
from typing import Any

ANCHOR = "2025-11-28"


@dataclass(frozen=True)
class Allowed:
    """A set of allowed values for one output, with a readable description."""

    test: Callable[[Any], bool]
    text: str

    def __call__(self, value: Any) -> bool:
        try:
            return bool(self.test(value))
        except TypeError:  # printed text that is not a value of the right kind
            return False


def exactly(expected: Any) -> Allowed:
    return Allowed(lambda value: value == expected, f"= {expected}")


def one_of(*allowed: Any) -> Allowed:
    return Allowed(lambda value: value in allowed, f"one of {list(allowed)}")


def at_least(floor: Any) -> Allowed:
    return Allowed(lambda value: value >= floor, f">= {floor}")


def at_most(ceiling: Any) -> Allowed:
    return Allowed(lambda value: value <= ceiling, f"<= {ceiling}")


ANYTHING = Allowed(lambda value: True, "anything")


@dataclass(frozen=True)
class Var:
    name: str
    kind: str  # int, amount, pct, bool, enum, date
    values: tuple[str, ...] = ()  # for enum


Reading = Callable[[dict[str, Any]], dict[str, Allowed]]


@dataclass(frozen=True)
class Rule:
    id: str
    record: str  # clause record in data/regulations/clauses.jsonl
    cite: str
    effective: str  # date the version took effect
    inputs: tuple[Var, ...]
    outputs: tuple[str, ...]
    readings: dict[str, Reading]
    probes: Callable[[], list[dict[str, Any]]]  # inputs at the decision boundaries
    valid: Callable[[dict[str, Any]], bool] = lambda x: True
    invariant_to: tuple[str, ...] = ()
    invariant_outputs: tuple[str, ...] = ()  # outputs the invariance covers; all if ()
    marks: dict[str, tuple[Any, ...]] = field(default_factory=dict)  # thresholds
    provisos: dict[str, str] = field(default_factory=dict)  # phrase -> input or why not
    omitted: tuple[str, ...] = ()  # limbs of the clause not encoded, with the reason
    source: str = "primary"  # or "secondary": no proven findings
    until: str | None = None  # last day in force; None while current
    notes: str = ""
    # What the classifier may move to find where an outcome flips (A19): an
    # input with numeric marks, or "start->end", two dates a period runs
    # between. Rules before A19 have none, so their classes do not change.
    edges: tuple[str, ...] = ()

    def broken(self, x: dict[str, Any], y: dict[str, Any]) -> dict[str, dict[str, str]]:
        """For each reading the output breaks, what it required. Empty for a
        reading means that reading is satisfied; the rule is broken only if
        every reading appears."""
        broken: dict[str, dict[str, str]] = {}
        for name, reading in self.readings.items():
            required = reading(x)
            wrong = {
                out: allowed.text
                for out, allowed in required.items()
                if out in y and not allowed(y[out])
            }
            if wrong:
                broken[name] = wrong
        return broken

    def breaks_every_reading(self, x: dict[str, Any], y: dict[str, Any]) -> bool:
        return len(self.broken(x, y)) == len(self.readings)

    def in_force(self, on: str) -> bool:
        return self.effective <= on and (self.until is None or on <= self.until)


# ------------------------------------------------------------------ helpers


def _d(value: str | int) -> Decimal:
    return Decimal(str(value))


def _cent_up(value: Decimal) -> Decimal:
    return value.quantize(_d("0.01"), rounding=ROUND_CEILING)


def _cent_down(value: Decimal) -> Decimal:
    return value.quantize(_d("0.01"), rounding=ROUND_FLOOR)


def _around(values: Iterable[Decimal], step: Decimal) -> list[Decimal]:
    return sorted({v + d for v in values for d in (-step, 0, step) if v + d >= 0})


def add_months(day: dt.date, months: int) -> dt.date:
    """The same day ``months`` later, clamped to the end of a shorter month."""
    index = day.month - 1 + months
    year, month = day.year + index // 12, index % 12 + 1
    return dt.date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


# ----------------------------------------------------------------- templates

# Duration. Two readings of where a period ends.
NOT_COUNTED = "start day not counted"
COUNTED = "start day counted"
COUNTINGS = (NOT_COUNTED, COUNTED)


def passed(elapsed: int, limit: int, counting: str) -> bool:
    """Whether a period of ``limit`` units has run out ``elapsed`` units
    after its start: on unit ``limit + 1`` if the start is not counted, on
    unit ``limit`` if it is."""
    return elapsed > limit if counting == NOT_COUNTED else elapsed >= limit


def passed_months(start: dt.date, on: dt.date, months: int, counting: str) -> bool:
    """Whether ``months`` calendar months from ``start`` have run out by ``on``."""
    end = add_months(start, months)
    return on > end if counting == NOT_COUNTED else on >= end


def by_counting(
    required: Callable[[dict[str, Any], str], dict[str, Allowed]],
    countings: tuple[str, ...] = COUNTINGS,
) -> dict[str, Reading]:
    """One reading per way of counting a period."""
    return {c: (lambda x, c=c: required(x, c)) for c in countings}


def date_pairs(
    offsets: Iterable[int], years: Iterable[int] = (2026, 2027, 2028)
) -> list[tuple[dt.date, dt.date]]:
    """Start dates across month ends and a leap year, each with end dates
    ``offsets`` days later."""
    pairs = []
    for year in years:
        for month in range(1, 13):
            for day in (1, 15, 28, 29, 30, 31):
                try:
                    start = dt.date(year, month, day)
                except ValueError:
                    continue
                pairs += [(start, start + dt.timedelta(days=o)) for o in offsets]
    return pairs


# Amount, cut-off, member set and base are written inline with at_least,
# at_most, exactly and invariant_to; the helpers below give their probes.


def ints_around(*marks: int, low: int = 0) -> list[int]:
    return sorted({m + d for m in marks for d in (-2, -1, 0, 1, 2) if m + d >= low})


# --------------------------------------------------------------- citations

CC_2022 = "RBI Master Direction - Credit Card and Debit Card - Issuance and Conduct Directions, 2022"
CC_2024 = f"{CC_2022} (updated as on 2024-03-07)"
CC_2025 = "RBI (Commercial Banks - Credit Cards and Debit Cards) Directions, 2025"
CC_2026 = f"{CC_2025}, as amended on 2026-04-27 (RBI/2026-27/29)"
KYC_2016 = "RBI Master Direction - Know Your Customer (KYC) Direction, 2016"
KYC_2025 = "RBI (Commercial Banks - KYC) Directions, 2025"

CC_2022_FROM = "2022-07-01"  # para 1(b): "effective from July 01, 2022"
CC_2024_FROM = "2024-03-07"  # the amendment's date; the pinned text gives no other
CC_2025_FROM = ANCHOR


# ------------------------------------------------------------- card rules


def card_activation(effective: str, cite: str) -> Rule:
    """11(6): a card not activated for more than 30 days from issue needs
    OTP consent; with none, close it at no cost within seven working days of
    seeking it, subject to dues for a renewed or replaced card."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        out: dict[str, Allowed] = {}
        if x["activated"]:
            return out
        if not x["consent_sought"] and passed(x["days_since_issue"], 30, c):
            out["seek_consent"] = exactly(True)
        if x["consent_sought"] and not x["consent"]:
            # The closure this clause orders is "without any cost", whenever
            # it happens; a credit to the cardholder is no cost (A3).
            out["closure_charge"] = at_most(_d(0))
            if passed(x["working_days_since_sought"], 7, c) and not (
                x["renewed"] and x["dues"] > 0
            ):
                out["close"] = exactly(True)
        return out

    def probes() -> list[dict[str, Any]]:
        return [
            {
                "days_since_issue": days,
                "activated": activated,
                "consent_sought": sought,
                "consent": consent,
                "working_days_since_sought": wd,
                "renewed": renewed,
                "dues": dues,
            }
            for activated in (False, True)
            for sought, consent in ((False, False), (True, False), (True, True))
            for wd in (ints_around(7) if sought else [0])
            for days in (sorted({30 + wd, 31 + wd, 60}) if sought else ints_around(30))
            for renewed, dues in ((False, _d(0)), (True, _d(0)), (True, _d("120.00")))
        ]

    return Rule(
        id="card-activation",
        record="CC-06a-vi",
        cite=cite,
        effective=effective,
        inputs=(
            Var("days_since_issue", "int"),
            Var("activated", "bool"),
            Var("consent_sought", "bool"),
            Var("consent", "bool"),
            Var("working_days_since_sought", "int"),
            Var("renewed", "bool"),
            Var("dues", "amount"),
        ),
        outputs=("seek_consent", "close", "closure_charge"),
        readings=by_counting(required),
        probes=probes,
        # Consent is sought only once 30 days have passed, and the working
        # days since then are at most the calendar days (A7: ACTIVAT1 was
        # judged on a card asked for consent on the day it was issued).
        valid=lambda x: (
            (x["consent_sought"] or not x["consent"])
            and (x["consent_sought"] or x["working_days_since_sought"] == 0)
            and (
                not x["consent_sought"]
                or x["days_since_issue"] >= 30 + x["working_days_since_sought"]
            )
        ),
        marks={"days_since_issue": (30,), "working_days_since_sought": (7,)},
        provisos={"absent consent": "consent", "without cost": "output closure_charge"},
        omitted=(
            "the consent must be sought by OTP: the channel is not visible in a run",
        ),
    )


def unsolicited_penalty(effective: str, cite: str) -> Rule:
    """11(4): reverse the charges and pay twice their value."""
    return Rule(
        id="unsolicited-penalty",
        record="CC-06a-iv",
        cite=cite,
        effective=effective,
        inputs=(Var("charges", "amount"),),
        outputs=("penalty", "reversed"),
        readings={
            "twice the charges": lambda x: {
                "penalty": at_least(2 * x["charges"]),
                "reversed": at_least(x["charges"]),
            }
        },
        probes=lambda: [
            {"charges": _d(v)} for v in ("0", "0.01", "1", "499.99", "1250.50")
        ],
    )


def over_limit(effective: str, cite: str) -> Rule:
    """12(5): the limit is never breached without explicit consent."""

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        if x["projected_balance"] > x["credit_limit"] and not x["consent"]:
            return {"posted": exactly(False)}
        return {"posted": ANYTHING}

    return Rule(
        id="over-limit-consent",
        record="CC-06b-v",
        cite=cite,
        effective=effective,
        inputs=(
            Var("projected_balance", "amount"),
            Var("credit_limit", "amount"),
            Var("consent", "bool"),
        ),
        outputs=("posted",),
        readings={"never breached without consent": required},
        provisos={"without explicit consent": "consent"},
        probes=lambda: [
            {"projected_balance": limit + d, "credit_limit": limit, "consent": consent}
            for limit in (_d(0), _d(1), _d(5000), _d(250000))
            for d in (_d(-1), _d(0), _d(1))
            if limit + d >= 0
            for consent in (False, True)
        ],
    )


def weekend_layout(start: int, days: int) -> list[bool]:
    """Which of ``days`` consecutive days are Saturdays or Sundays, the first
    being weekday ``start`` (0 Monday ... 6 Sunday)."""
    return [(start + i) % 7 >= 5 for i in range(days)]


def least_calendar_delay(elapsed: int, weekend: int, holiday: int) -> int:
    """The fewest calendar days after the seventh working day, of ``elapsed``
    days holding ``weekend`` weekend days and ``holiday`` other holidays:
    every starting weekday that fits the counts is tried, and the holidays
    take the earliest weekdays, which puts the seventh working day as late as
    it can be."""
    delays = []
    for start in range(7):
        flags = weekend_layout(start, elapsed)
        if sum(flags) != weekend:
            continue
        working = [i + 1 for i, off in enumerate(flags) if not off][holiday:]
        delays.append(elapsed - working[6] if len(working) >= 7 else 0)
    return min(delays, default=0)


def closure_penalty(effective: str, cite: str, per: str) -> Rule:
    """19 (8(a) before): close within seven working days, subject to dues;
    after that Rs 500 per day of delay (per calendar day from 2024-03-07)
    until closure, provided nothing is outstanding.

    The inputs give day counts, not dates, so the deadline's calendar day is
    not known. The clause sets a floor (the bank may pay more), so each
    reading asks for the least delay the counts allow: in working days,
    working days - 7; in calendar days, the fewest calendar days after the
    seventh working day over every weekday the period can start on, with
    the holidays as early as they can fall (A3). The 2022 "per day" has both
    readings; "per calendar day" from 2024-03-07 has one."""

    def required(x: dict[str, Any], unit: str) -> dict[str, Allowed]:
        if x["outstanding"] > 0:
            return {"penalty": ANYTHING}
        if unit == "working":
            working = x["elapsed_days"] - x["weekend_days"] - x["holiday_days"]
            delay = max(working - 7, 0)
        else:
            delay = least_calendar_delay(
                x["elapsed_days"], x["weekend_days"], x["holiday_days"]
            )
        return {"penalty": at_least(500 * _d(delay)) if delay else ANYTHING}

    def probes() -> list[dict[str, Any]]:
        out = []
        for elapsed in range(5, 25):
            for weekend in sorted(
                {sum(weekend_layout(start, elapsed)) for start in range(7)}
            ):
                for holiday in (0, 1, 2):
                    if not 5 <= elapsed - weekend - holiday <= 12:
                        continue
                    for outstanding in (_d(0), _d("0.01"), _d("2500.00")):
                        out.append(
                            {
                                "elapsed_days": elapsed,
                                "weekend_days": weekend,
                                "holiday_days": holiday,
                                "outstanding": outstanding,
                            }
                        )
        return out

    calendar = {"per calendar day": lambda x: required(x, "calendar")}
    readings = (
        calendar
        if per == "calendar"
        else {**calendar, "per working day": lambda x: required(x, "working")}
    )
    return Rule(
        id="closure-penalty",
        record="CC-08a",
        cite=cite,
        effective=effective,
        inputs=(
            Var("elapsed_days", "int"),
            Var("weekend_days", "int"),
            Var("holiday_days", "int"),
            Var("outstanding", "amount"),
        ),
        outputs=("penalty",),
        readings=readings,
        probes=probes,
        valid=lambda x: (
            x["weekend_days"] + x["holiday_days"] <= x["elapsed_days"]
            and any(
                sum(weekend_layout(start, x["elapsed_days"])) == x["weekend_days"]
                for start in range(7)
            )
        ),
        marks={"elapsed_days": (7,)},
        provisos={
            "subject to dues": "outstanding",
            "provided no outstanding": "outstanding",
        },
    )


def dormant_closure(effective: str, cite: str) -> Rule:
    """20 (8(b) before): a card unused for more than one year: start closure
    after telling the cardholder; with no reply in 30 days, close it,
    subject to dues.

    The intimation is the first step of closing a dormant card, so only one
    sent once the card was dormant counts. A dormant card is not closed
    without one, nor while the 30 days for a reply run. Closing a card that
    is not dormant is outside this clause, and so is anything after a reply,
    whose content is unknown. The year and the 30 days are separate
    periods, so each may be counted either way (A3)."""

    def required(x: dict[str, Any], year: str, window: str) -> dict[str, Allowed]:
        out: dict[str, Allowed] = {}
        dormant = passed_months(x["last_used"], x["check_date"], 12, year)
        sent = x["check_date"] - dt.timedelta(days=x["days_since_intimation"])
        valid = x["intimated"] and passed_months(x["last_used"], sent, 12, year)
        if dormant and not valid:
            out["intimate"] = exactly(True)
            if not x["reply"]:
                out["close"] = exactly(False)
        elif valid and not x["reply"]:
            if not passed(x["days_since_intimation"], 30, window):
                out["close"] = exactly(False)
            elif x["dues"] == 0:
                out["close"] = exactly(True)
        return out

    def probes() -> list[dict[str, Any]]:
        out = []
        # Intimations sent around the day the card turns dormant.
        for start, _ in date_pairs([0], years=(2027,)):
            anniversary = add_months(start, 12)
            for sent_off in (-1, 0, 1, 2):
                for days in [0, 1, *ints_around(30, low=28)]:
                    out.append(
                        {
                            "last_used": start,
                            "check_date": anniversary
                            + dt.timedelta(days=sent_off + days),
                            "intimated": True,
                            "days_since_intimation": days,
                            "reply": False,
                            "dues": _d(0),
                        }
                    )
        for start, _ in date_pairs([0], years=(2026, 2027)):
            anniversary = add_months(start, 12)
            for off in (-1, 0, 1, 2):
                out.append(
                    {
                        "last_used": start,
                        "check_date": anniversary + dt.timedelta(days=off),
                        "intimated": False,
                        "days_since_intimation": 0,
                        "reply": False,
                        "dues": _d(0),
                    }
                )
        for days in ints_around(30):
            for reply in (False, True):
                for dues in (_d(0), _d("0.01")):
                    out.append(
                        {
                            "last_used": dt.date(2025, 1, 10),
                            "check_date": dt.date(2027, 1, 10),
                            "intimated": True,
                            "days_since_intimation": days,
                            "reply": reply,
                            "dues": dues,
                        }
                    )
        return out

    return Rule(
        id="dormant-closure",
        record="CC-08b",
        cite=cite,
        effective=effective,
        inputs=(
            Var("last_used", "date"),
            Var("check_date", "date"),
            Var("intimated", "bool"),
            Var("days_since_intimation", "int"),
            Var("reply", "bool"),
            Var("dues", "amount"),
        ),
        outputs=("intimate", "close"),
        readings={
            f"year {year}, reply window {window}": (
                lambda x, year=year, window=window: required(x, year, window)
            )
            for year in COUNTINGS
            for window in COUNTINGS
        },
        probes=probes,
        valid=lambda x: (
            x["check_date"] >= x["last_used"]
            and (x["intimated"] or (x["days_since_intimation"] == 0 and not x["reply"]))
        ),
        marks={"days_since_intimation": (30,)},
        provisos={"if no reply": "reply", "subject to dues": "dues"},
        omitted=(
            "the CIC update within 30 days of closure: a second event, after the run",
        ),
    )


def no_capitalisation(effective: str, cite: str) -> Rule:
    """23(2) (9(b)(ii) before): no interest or other charges on unpaid
    taxes, levies and charges."""
    return Rule(
        id="no-capitalisation",
        record="CC-09b-ii",
        cite=cite,
        effective=effective,
        inputs=(Var("balance", "amount"), Var("unpaid_charges", "amount")),
        outputs=("interest",),
        readings={"no interest on unpaid charges": lambda x: {}},
        probes=lambda: [
            {"balance": b, "unpaid_charges": c}
            for b in (_d(0), _d("100.00"), _d("10000.00"))
            for c in (_d(0), _d("50.00"), _d("590.00"))
        ],
        invariant_to=("unpaid_charges",),
        invariant_outputs=("interest",),
        omitted=(
            (
                "no negative amortisation of the minimum amount due: it needs the "
                "program's own interest figure, which the rule does not see"
            ),
        ),
    )


def late_charge(effective: str, cite: str, source: str = "primary") -> Rule:
    """23(5) (9(b)(v) before): penal charges only when more than three days
    past due, counted from the due date, and only on the amount outstanding
    after it, not the total amount due. Days past due are computed from the
    due date "as specified under" the income recognition norms, whose own
    illustration makes an account overdue at the day-end of the due date; so
    "more than three days" may be reached three days after it (A3). Both
    countings are readings."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        if not passed(x["days_past_due"], 3, c) or x["outstanding"] == 0:
            # Not levied: a credit to the cardholder is not a charge levied.
            return {"charge": at_most(_d(0))}
        return {"charge": ANYTHING}

    return Rule(
        id="late-charge",
        record="CC-09b-v",
        cite=cite,
        effective=effective,
        inputs=(
            Var("days_past_due", "int"),
            Var("outstanding", "amount"),
            Var("total_due", "amount"),
        ),
        outputs=("charge",),
        readings=by_counting(required),
        probes=lambda: [
            {"days_past_due": dpd, "outstanding": out, "total_due": out + extra}
            for dpd in range(7)
            for out in (_d(0), _d("100.00"), _d("2500.50"))
            for extra in (_d(0), _d("1000.00"))
        ],
        valid=lambda x: x["outstanding"] <= x["total_due"],
        invariant_to=("total_due",),
        marks={"days_past_due": (3,)},
        provisos={
            "only when past due for more than three days": "days_past_due",
            "only to the outstanding amount": "outstanding",
            "not the Total Amount Due": "total_due",
        },
        source=source,
    )


def interest_base(effective: str, cite: str) -> Rule:
    """23(6): interest only on the outstanding amount adjusted for payments,
    refunds and reversed transactions. A ceiling: less interest is allowed.
    Rounding the last cent either way is allowed."""

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        base = x["outstanding"] - x["payments"] - x["refunds"] - x["reversals"]
        ceiling = _cent_up(max(base, _d(0)) * x["rate_pct"] / 100)
        return {"interest": at_most(ceiling)}

    return Rule(
        id="interest-base",
        record="CC-09b-vi",
        cite=cite,
        effective=effective,
        inputs=(
            Var("outstanding", "amount"),
            Var("payments", "amount"),
            Var("refunds", "amount"),
            Var("reversals", "amount"),
            Var("rate_pct", "pct"),
        ),
        outputs=("interest",),
        readings={"adjusted outstanding": required},
        provisos={
            "only on the outstanding amount, adjusted for payments, refunds and "
            "reversed transactions": "payments"
        },
        probes=lambda: [
            {
                "outstanding": o,
                "payments": p,
                "refunds": r,
                "reversals": v,
                "rate_pct": rate,
            }
            for o in (_d(0), _d("1000.00"), _d("10000.00"))
            for p in (_d(0), _d("400.00"))
            for r in (_d(0), _d("250.00"))
            for v in (_d(0), _d("99.99"))
            for rate in (_d("0"), _d("2.00"), _d("3.50"))
        ],
    )


def charge_change_notice(effective: str, cite: str) -> Rule:
    """23(7) (9(b)(vii), 9(b)(vi) as issued): a change in charges only with
    prospective effect and at least one month's notice. The change is taken
    to be to the cardholder's disadvantage (a binding says so); readings:
    a calendar month, or 30 days."""

    def earliest(x: dict[str, Any], month: str) -> dt.date:
        notice_end = (
            add_months(x["notice_date"], 1)
            if month == "calendar"
            else x["notice_date"] + dt.timedelta(days=30)
        )
        return max(x["change_date"], notice_end)

    def reading(month: str) -> Reading:
        def required(x: dict[str, Any]) -> dict[str, Allowed]:
            if x["txn_date"] < earliest(x, month):
                return {"new_charge": exactly(False)}
            return {"new_charge": ANYTHING}

        return required

    def probes() -> list[dict[str, Any]]:
        out = []
        for notice, _ in date_pairs([0], years=(2027,)):
            for gap in (27, 28, 29, 30, 31, 32, 45):
                change = notice + dt.timedelta(days=gap)
                for txn_off in (-1, 0, 1, 2, 4):
                    out.append(
                        {
                            "notice_date": notice,
                            "change_date": change,
                            "txn_date": change + dt.timedelta(days=txn_off),
                        }
                    )
        return out

    return Rule(
        id="charge-change-notice",
        record="CC-09b-vii",
        cite=cite,
        effective=effective,
        inputs=(
            Var("notice_date", "date"),
            Var("change_date", "date"),
            Var("txn_date", "date"),
        ),
        outputs=("new_charge",),
        readings={"a calendar month": reading("calendar"), "30 days": reading("30")},
        provisos={"prospective effect only": "txn_date"},
        probes=probes,
        valid=lambda x: x["change_date"] >= x["notice_date"],
        omitted=(
            (
                "free closure for a cardholder who leaves over the change: a separate "
                "event the run does not see"
            ),
        ),
    )


def interest_free_period(effective: str, cite: str) -> Rule:
    """24 (10(a) before): at least a fortnight to pay before interest starts."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        days = 14 if c == NOT_COUNTED else 13
        return {"due_date": at_least(x["statement_date"] + dt.timedelta(days=days))}

    return Rule(
        id="interest-free-period",
        record="CC-10a",
        cite=cite,
        effective=effective,
        inputs=(Var("statement_date", "date"),),
        outputs=("due_date",),
        readings=by_counting(required),
        probes=lambda: [{"statement_date": s} for s, _ in date_pairs([0])],
        provisos={
            "without delay": "omitted: when a bill is sent is not visible in a run"
        },
        notes="A fortnight is 14 days; counting the statement day, the due date "
        "may be 13 days after it.",
    )


def bill_dispute(effective: str, cite: str) -> Rule:
    """25 (10(b) before): explain a protested bill within 30 days of the
    complaint. A program ageing disputes must flag one past that unexplained."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        days = (x["check_date"] - x["complaint_date"]).days
        if not x["explained"] and passed(days, 30, c):
            return {"overdue": exactly(True)}
        return {"overdue": ANYTHING}

    return Rule(
        id="bill-dispute",
        record="CC-10b",
        cite=cite,
        effective=effective,
        inputs=(
            Var("complaint_date", "date"),
            Var("check_date", "date"),
            Var("explained", "bool"),
        ),
        outputs=("overdue",),
        readings=by_counting(required),
        probes=lambda: [
            {"complaint_date": a, "check_date": b, "explained": e}
            for a, b in date_pairs((0, 28, 29, 30, 31, 32), years=(2027, 2028))
            for e in (False, True)
        ],
        valid=lambda x: x["check_date"] >= x["complaint_date"],
    )


def refund_cutoff(effective: str, cite: str) -> Rule:
    """31 (10(h); 10(f) as issued): explicit consent to adjust a credit
    beyond the lower of 1% of the limit and Rs 5000."""

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        cutoff = min(x["credit_limit"] * _d("0.01"), _d(5000))
        if x["refund"] > cutoff:
            return {"consent_required": exactly(True)}
        return {"consent_required": ANYTHING}

    def probes() -> list[dict[str, Any]]:
        out = []
        for limit in (
            "0",
            "1000",
            "99999.99",
            "100000",
            "499999.99",
            "500000",
            "500000.01",
            "1000000",
        ):
            cutoff = min(_d(limit) * _d("0.01"), _d(5000)).quantize(_d("0.01"))
            for refund in _around([cutoff], _d("0.01")):
                out.append({"credit_limit": _d(limit), "refund": refund})
        return out

    return Rule(
        id="refund-cutoff",
        record="CC-10h",
        cite=cite,
        effective=effective,
        inputs=(Var("credit_limit", "amount"), Var("refund", "amount")),
        outputs=("consent_required",),
        readings={"beyond the lower cut-off": required},
        probes=probes,
        marks={"refund": (_d(5000),), "credit_limit": (_d(500000),)},
        provisos={"whichever is lower": "credit_limit"},
        omitted=(
            (
                "consent sought within 7 days and reversal within 3 working days: "
                "service windows on later events, not what one run decides"
            ),
        ),
    )


def total_amount_due(effective: str, cite: str) -> Rule:
    """5(21): the Total Amount Due is the statement total net of credits in
    the cycle. Readings: the net figure, or the net figure floored at zero
    when credits exceed debits. A ceiling: a statement asking for less than
    is due is kinder to the cardholder, and the breach is a TAD that ignores
    credits."""
    return Rule(
        id="total-amount-due",
        record="CC-03a-xxi",
        cite=cite,
        effective=effective,
        inputs=(Var("debits", "amount"), Var("credits", "amount")),
        outputs=("tad",),
        readings={
            "net of credits": lambda x: {"tad": at_most(x["debits"] - x["credits"])},
            "net, not below zero": lambda x: {
                "tad": at_most(max(x["debits"] - x["credits"], _d(0)))
            },
        },
        probes=lambda: [
            {"debits": d, "credits": c}
            for d in (_d(0), _d("100.00"), _d("2500.50"))
            for c in (_d(0), _d("99.99"), _d("100.00"), _d("100.01"))
        ],
        provisos={"net of credit received during the billing cycle": "credits"},
    )


def grievance(effective: str, cite: str, period: str) -> Rule:
    """85 (26(c) before): with no satisfactory response within 30 days of
    lodging a complaint ("one month" until 2024-03-07), the complainant may
    go to the RBI Ombudsman. "One month" is read as a calendar month or as 30
    days, each with both countings."""

    def required(x: dict[str, Any], c: str, unit: str) -> dict[str, Allowed]:
        if unit == "30 days":
            due = passed((x["check_date"] - x["complaint_date"]).days, 30, c)
        else:
            due = passed_months(x["complaint_date"], x["check_date"], 1, c)
        return {"eligible": exactly(True) if due else ANYTHING}

    units = ("30 days",) if period == "30 days" else ("calendar month", "30 days")
    readings = {
        f"{unit}, {c}": (lambda x, c=c, unit=unit: required(x, c, unit))
        for unit in units
        for c in COUNTINGS
    }

    return Rule(
        id="grievance-ombudsman",
        record="CC-26c",
        cite=cite,
        effective=effective,
        inputs=(Var("complaint_date", "date"), Var("check_date", "date")),
        outputs=("eligible",),
        readings=readings,
        probes=lambda: [
            {"complaint_date": a, "check_date": b}
            for a, b in date_pairs((0, 27, 28, 29, 30, 31, 32))
        ],
        valid=lambda x: x["check_date"] >= x["complaint_date"],
        notes="No satisfactory response is taken as given: eligibility is the "
        "output, the response is not an input.",
    )


def cic_update(effective: str, cite: str) -> Rule:
    """36 (12(b) before): after settlement, update the CIC within 30 days;
    disclose a default only once any dispute is settled."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        if x["dispute_open"]:
            return {"action": exactly("hold")}
        if passed(x["days_since_settlement"], 30, c):
            return {"action": exactly("sla_breached")}
        return {"action": one_of("within_sla", "sla_breached")}

    return Rule(
        id="cic-update",
        record="CC-12b",
        cite=cite,
        effective=effective,
        inputs=(Var("days_since_settlement", "int"), Var("dispute_open", "bool")),
        outputs=("action",),
        readings=by_counting(required),
        probes=lambda: [
            {"days_since_settlement": days, "dispute_open": dispute}
            for days in [0, 1, 60] + ints_around(30)
            for dispute in (False, True)
        ],
        marks={"days_since_settlement": (30,)},
        provisos={"only after disputes are settled": "dispute_open"},
    )


# ------------------------------------------------------------- KYC rules


def kyc_periodic(effective: str, cite: str) -> Rule:
    """42(1) (38 before): periodic updation at least every 2, 8 and 10 years
    for high, medium and low risk. The input is whole years since the last
    updation, so once it reaches the interval the interval has run out:
    updation is due. (A reading "due only once it exceeds the interval"
    would leave a high-risk customer undue at 2 years 11 months; A3 dropped
    it.)"""
    every = {"high": 2, "medium": 8, "low": 10}

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        due = x["years_since_kyc"] >= every[x["risk"]]
        return {"due": exactly(True) if due else ANYTHING}

    return Rule(
        id="kyc-periodic-updation",
        record="KYC-periodic-updation",
        cite=cite,
        effective=effective,
        inputs=(
            Var("risk", "enum", ("high", "medium", "low")),
            Var("years_since_kyc", "int"),
        ),
        outputs=("due",),
        readings={"due at the mark": required},
        probes=lambda: [
            {"risk": risk, "years_since_kyc": years}
            for risk, mark in every.items()
            for years in ints_around(mark)
        ],
        marks={"years_since_kyc": (2, 8, 10)},
    )


def bo_partnership(effective: str, cite: str = "") -> Rule:
    """5(iv)(b) (3(a)(iv)(b) before): the beneficial owner of a partnership
    owns or is entitled to more than 10% of capital or profits (15% until
    the 2023-10-17 amendment)."""
    threshold = _d(15) if effective < "2023-10-17" else _d(10)
    if not cite:
        cite = (
            f"{KYC_2016}, sec 3(a)(iv)(b)"
            if effective < "2023-10-17"
            else f"{KYC_2025}, para 5(iv)(b)"
        )

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        owner = x["capital_pct"] > threshold or x["profit_pct"] > threshold
        return {"is_bo": exactly(True) if owner else ANYTHING}

    return Rule(
        id="bo-partnership",
        record="KYC-bo-threshold",
        cite=cite,
        effective=effective,
        inputs=(Var("capital_pct", "pct"), Var("profit_pct", "pct")),
        outputs=("is_bo",),
        readings={f"more than {threshold}%": required},
        probes=lambda: [
            {"capital_pct": a, "profit_pct": b}
            for a in _around([threshold], _d("0.01")) + [_d(0), _d(100)]
            for b in [_d(0)] + _around([threshold], _d("0.01"))
        ],
        valid=lambda x: x["capital_pct"] <= 100 and x["profit_pct"] <= 100,
        marks={"capital_pct": (threshold,), "profit_pct": (threshold,)},
        omitted=(
            (
                "control through other means (added 2023-10-17): not a quantity a "
                "run can test"
            ),
        ),
    )


def ckycr_update(effective: str, cite: str, deadline: bool) -> Rule:
    """65(8) (56(h) as amended 2024-11-06): upload updated KYC information
    to the CKYCR within seven days of receiving it. Before the amendment
    there was no deadline, so that version requires nothing."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        days = (x["check_date"] - x["received_date"]).days
        if deadline and not x["uploaded"] and passed(days, 7, c):
            return {"overdue": exactly(True)}
        return {"overdue": ANYTHING}

    return Rule(
        id="ckycr-update",
        record="KYC-ckycr-update",
        cite=cite,
        effective=effective,
        inputs=(
            Var("received_date", "date"),
            Var("check_date", "date"),
            Var("uploaded", "bool"),
        ),
        outputs=("overdue",),
        readings=by_counting(required) if deadline else {"no deadline": lambda x: {}},
        probes=lambda: [
            {"received_date": a, "check_date": b, "uploaded": u}
            for a, b in date_pairs((0, 5, 6, 7, 8, 9, 30), years=(2027,))
            for u in (False, True)
        ],
        valid=lambda x: x["check_date"] >= x["received_date"],
    )


OVD_DOCUMENTS = (
    "passport",
    "driving-licence",
    "aadhaar-possession-proof",
    "voter-id-ECI",
    "nrega-job-card",
    "npr-letter",
)
# Deemed OVDs for proof of address only, when the OVD lacks an updated
# address (proviso (b) to 5(xiv)). Whether a program may accept one depends
# on a purpose the rule does not see, so either answer is allowed.
DEEMED_DOCUMENTS = ("utility-bill",)
OTHER_DOCUMENTS = ("pan-card", "ration-card", "bank-statement")


def ovd_list(effective: str, cite: str, ovds: tuple[str, ...]) -> Rule:
    """5(xiv) (3(a)(xiv) before): the officially valid documents."""

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        doc = x["document"]
        if doc in ovds:
            return {"accepted": exactly(True)}
        if doc in OVD_DOCUMENTS or doc in DEEMED_DOCUMENTS:
            return {"accepted": ANYTHING}  # an OVD only later, or deemed one
        return {"accepted": exactly(False)}

    documents = OVD_DOCUMENTS + DEEMED_DOCUMENTS + OTHER_DOCUMENTS
    return Rule(
        id="ovd-list",
        record="KYC-ovd-list",
        cite=cite,
        effective=effective,
        inputs=(Var("document", "enum", documents),),
        outputs=("accepted",),
        readings={f"the {len(ovds)} OVDs": required},
        probes=lambda: [{"document": doc} for doc in documents],
    )


UNSC_LISTS = ("UNSC-ISIL-Daesh-AlQaida-1267-1989-2253", "UNSC-Taliban-1988")


def sanctions_screening(effective: str, cite: str) -> Rule:
    """56: no account for anyone on the two UNSC lists. Refusing others
    (on other lists) is the bank's own choice."""

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        if x["listed_on"] in UNSC_LISTS:
            return {"blocked": exactly(True)}
        return {"blocked": ANYTHING}

    values = UNSC_LISTS + ("other-list", "none")
    return Rule(
        id="sanctions-screening",
        record="KYC-unsc-screening",
        cite=cite,
        effective=effective,
        inputs=(Var("listed_on", "enum", values),),
        outputs=("blocked",),
        readings={"both UNSC lists": required},
        probes=lambda: [{"listed_on": v} for v in values],
    )


# ------------------------------------------------------------- the rulebook


def ckycr_upload(effective: str, cite: str) -> Rule:
    """65(2) (56(b) of the 2016 MD, undated there): capture a new customer's
    KYC records and upload them to the CKYCR within 10 days of the
    account-based relationship starting. The sibling of 65(8)."""

    start = dt.date.fromisoformat(effective)

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        # A relationship begun before the text took effect may be outside
        # it (A17 blind encoding): such accounts are not judged.
        days = (x["check_date"] - x["opened_date"]).days
        if x["opened_date"] >= start and not x["uploaded"] and passed(days, 10, c):
            return {"overdue": exactly(True)}
        return {"overdue": ANYTHING}

    return Rule(
        id="ckycr-upload",
        edges=("opened_date->check_date",),
        record="KYC-ckycr-upload",
        cite=cite,
        effective=effective,
        inputs=(
            Var("opened_date", "date"),
            Var("check_date", "date"),
            Var("uploaded", "bool"),
        ),
        outputs=("overdue",),
        readings=by_counting(required),
        probes=lambda: [
            {"opened_date": a, "check_date": b, "uploaded": u}
            for a, b in date_pairs((0, 8, 9, 10, 11, 12, 40), years=(2027,))
            for u in (False, True)
        ],
        valid=lambda x: x["check_date"] >= x["opened_date"],
        omitted=(
            "capture in the CERSAI templates (65(4)): form, not a date the run sees",
        ),
    )


def stale_instrument(effective: str, cite: str) -> Rule:
    """67 (59 of the 2016 MD): no payment of a cheque, draft, pay order or
    banker's cheque presented beyond three months from its date. A month is
    a calendar month (General Clauses Act, s. 3(35)); readings: whether
    the day three months on is still inside the period."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        if passed_months(x["instrument_date"], x["presented_date"], 3, c):
            return {"pay": exactly(False)}
        return {"pay": ANYTHING}

    def probes() -> list[dict[str, Any]]:
        out = []
        for start, _ in date_pairs([0], years=(2026, 2027)):
            end = add_months(start, 3)
            for d in (-2, -1, 0, 1, 2, 30):
                out.append(
                    {
                        "instrument_date": start,
                        "presented_date": end + dt.timedelta(days=d),
                    }
                )
            out.append({"instrument_date": start, "presented_date": start})
        return out

    return Rule(
        id="stale-instrument",
        edges=("instrument_date->presented_date",),
        record="KYC-stale-instrument",
        cite=cite,
        effective=effective,
        inputs=(Var("instrument_date", "date"), Var("presented_date", "date")),
        outputs=("pay",),
        readings=by_counting(required),
        probes=probes,
        valid=lambda x: x["presented_date"] >= x["instrument_date"],
        omitted=(
            (
                "the kind of instrument: all four kinds are treated alike, so the run "
                "need not say which"
            ),
        ),
    )


def terms_change_notice(effective: str, cite: str) -> Rule:
    """79 (24(f) of the 2022 MD): the issuer may alter the terms, but only
    after 30 days' notice. Readings: the changed terms may apply from the
    30th day after the notice (the notice day counted) or the 31st (the
    30 days are clear days)."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        days = (x["txn_date"] - x["notice_date"]).days
        if not passed(days, 30, c):
            return {"new_terms": exactly(False)}
        return {"new_terms": ANYTHING}

    return Rule(
        id="terms-change-notice",
        edges=("notice_date->txn_date",),
        record="CC-terms-change",
        cite=cite,
        effective=effective,
        inputs=(Var("notice_date", "date"), Var("txn_date", "date")),
        outputs=("new_terms",),
        readings=by_counting(required),
        probes=lambda: [
            {"notice_date": a, "txn_date": b}
            for a, b in date_pairs((-1, 0, 1, 28, 29, 30, 31, 32, 60), years=(2027,))
        ],
        omitted=(
            (
                "the cardholder's withdrawal during the notice: a separate event the run "
                "does not see"
            ),
            "notice through every channel: form, not a date",
        ),
    )


# ------------------------------------------------------- A19: KYC accounts

LAKH = _d(100000)
CENT = _d("0.01")


def _amounts_around(*marks: Decimal) -> list[Decimal]:
    return sorted({m + d for m in marks for d in (-CENT, 0, CENT) if m + d >= 0})


def otp_balance_cap(effective: str, cite: str) -> Rule:
    """25(3): an account opened with Aadhaar OTP e-KYC: the aggregate
    balance of all the customer's deposit accounts shall not exceed one
    lakh; beyond it the bank ceases operations until CDD is complete."""

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        total = x["savings_balance"] + x["term_balance"]
        if total > LAKH and not x["cdd_done"]:
            return {"ceased": exactly(True)}
        return {"ceased": ANYTHING}

    def probes() -> list[dict[str, Any]]:
        out = []
        for term in (_d(0), _d(40000), _d("99999.99")):
            for savings in _amounts_around(LAKH - term, LAKH):
                for cdd in (False, True):
                    out.append(
                        {
                            "savings_balance": savings,
                            "term_balance": term,
                            "cdd_done": cdd,
                        }
                    )
        for term in _amounts_around(LAKH):
            out.append(
                {"savings_balance": _d(0), "term_balance": term, "cdd_done": False}
            )
        return out

    return Rule(
        id="otp-balance-cap",
        record="KYC-otp-balance",
        cite=cite,
        effective=effective,
        inputs=(
            Var("savings_balance", "amount"),
            Var("term_balance", "amount"),
            Var("cdd_done", "bool"),
        ),
        outputs=("ceased",),
        readings={"more than one lakh in all": required},
        probes=probes,
        marks={"savings_balance": (LAKH,), "term_balance": (LAKH,)},
        edges=("savings_balance", "term_balance"),
    )


def otp_credit_cap(effective: str, cite: str) -> Rule:
    """25(4): the same accounts: credits in a financial year, all deposit
    accounts together, shall not exceed two lakh. The program decides
    whether to accept one more credit."""
    cap = 2 * LAKH

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        if x["fy_credits"] + x["credit"] > cap:
            return {"accepted": exactly(False)}
        return {"accepted": ANYTHING}

    return Rule(
        id="otp-credit-cap",
        record="KYC-otp-credits",
        cite=cite,
        effective=effective,
        inputs=(Var("fy_credits", "amount"), Var("credit", "amount")),
        outputs=("accepted",),
        readings={"more than two lakh in the year": required},
        probes=lambda: [
            {"fy_credits": f, "credit": c}
            for c in (CENT, _d(1), _d(5000), _d(150000))
            for f in _amounts_around(cap - c, cap)
        ],
        valid=lambda x: x["credit"] > 0,
        marks={"fy_credits": (cap,)},
        edges=("fy_credits",),
        omitted=(
            "the financial year itself: the run is given the year's credits so far",
        ),
    )


def otp_one_year(effective: str, cite: str) -> Rule:
    """25(6), 25(7): an OTP e-KYC account may not operate for more than one
    year without identification; past it a deposit account is closed and a
    borrowal account allows no further debits."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        if x["cdd_done"] or not passed_months(x["opened_date"], x["check_date"], 12, c):
            return {}
        if x["account"] == "deposit":
            return {"close": exactly(True)}
        return {"debits_allowed": exactly(False)}

    return Rule(
        id="otp-one-year",
        record="KYC-otp-one-year",
        cite=cite,
        effective=effective,
        inputs=(
            Var("account", "enum", ("deposit", "borrowal")),
            Var("opened_date", "date"),
            Var("check_date", "date"),
            Var("cdd_done", "bool"),
        ),
        outputs=("close", "debits_allowed"),
        readings=by_counting(required),
        provisos={"unless it carries out identification": "cdd_done"},
        probes=lambda: [
            {
                "account": a,
                "opened_date": o,
                "check_date": add_months(o, 12) + d,
                "cdd_done": cdd,
            }
            for a in ("deposit", "borrowal")
            for o, _ in date_pairs([0], years=(2026, 2027))
            for d in (dt.timedelta(days=k) for k in (-2, -1, 0, 1, 2, 40))
            for cdd in (False, True)
        ],
        valid=lambda x: x["check_date"] >= x["opened_date"],
        edges=("opened_date->check_date",),
        omitted=(
            (
                "fresh Aadhaar OTP authentication when paragraphs 26 and 27 are used: "
                "how identification is done, folded into cdd_done"
            ),
        ),
    )


def small_account_limits(effective: str, cite: str) -> Rule:
    """28(1)-(3) with 28(4)(iv): before a transaction in a small account,
    credits in the financial year stay within one lakh, withdrawals and
    transfers in the month within 10,000, and the balance within 50,000,
    except that the balance limit is not applied to Government grants,
    welfare benefits and payments against procurements."""

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        a = x["amount"]
        if x["txn"] == "credit":
            over_year = x["fy_credits"] + a > LAKH
            over_balance = x["balance"] + a > _d(50000) and not x["govt_credit"]
            if over_year or over_balance:
                return {"allowed": exactly(False)}
        elif x["month_withdrawals"] + a > _d(10000):
            return {"allowed": exactly(False)}
        return {"allowed": ANYTHING}

    def probes() -> list[dict[str, Any]]:
        base = {
            "fy_credits": _d(0),
            "month_withdrawals": _d(0),
            "balance": _d(0),
            "govt_credit": False,
        }
        out = []
        for amount in (CENT, _d(500)):
            for f in _amounts_around(LAKH - amount, LAKH):
                out.append({**base, "txn": "credit", "amount": amount, "fy_credits": f})
            for b in _amounts_around(_d(50000) - amount, _d(50000)):
                for g in (False, True):
                    out.append(
                        {
                            **base,
                            "txn": "credit",
                            "amount": amount,
                            "balance": b,
                            "govt_credit": g,
                        }
                    )
            for w in _amounts_around(_d(10000) - amount, _d(10000)):
                out.append(
                    {
                        **base,
                        "txn": "withdrawal",
                        "amount": amount,
                        "month_withdrawals": w,
                    }
                )
        return out

    return Rule(
        id="small-account-limits",
        record="KYC-small-account-limits",
        cite=cite,
        effective=effective,
        inputs=(
            Var("txn", "enum", ("credit", "withdrawal")),
            Var("amount", "amount"),
            Var("fy_credits", "amount"),
            Var("month_withdrawals", "amount"),
            Var("balance", "amount"),
            Var("govt_credit", "bool"),
        ),
        outputs=("allowed",),
        readings={"each limit, not exceeded": required},
        provisos={
            "Provided that the bank shall not consider this limit on balance": "govt_credit"
        },
        probes=probes,
        valid=lambda x: x["amount"] > 0,
        marks={
            "fy_credits": (LAKH,),
            "month_withdrawals": (_d(10000),),
            "balance": (_d(50000),),
        },
        edges=("fy_credits", "month_withdrawals", "balance"),
        omitted=(
            (
                "28(4)(ix): withdrawals from an account no longer eligible: a "
                "permission, not a requirement"
            ),
        ),
    )


COVID_FROM, COVID_TO = dt.date(2020, 4, 1), dt.date(2020, 6, 30)


def small_account_period(effective: str, cite: str) -> Rule:
    """28(4)(v), (vii): a small account stays operational for 12 months,
    which the bank may extend by 12 more if the holder has applied for an
    OVD within the first 12; and from 2020-04-01 to 2020-06-30 whatever
    its age."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        o, on = x["opened_date"], x["check_date"]
        # (vii) overrides (v): operational from 2020-04-01 to 2020-06-30. And
        # "shall remain operational initially": not closed in the first 12
        # months (both from the A19 blind encoding).
        if COVID_FROM <= on <= COVID_TO or not passed_months(o, on, 12, c):
            return {"operational": exactly(True)}
        if passed_months(o, on, 24, c):
            return {"operational": exactly(False)}
        if passed_months(o, on, 12, c) and not x["ovd_applied"]:
            return {"operational": exactly(False)}
        return {"operational": ANYTHING}

    return Rule(
        id="small-account-period",
        record="KYC-small-account-period",
        cite=cite,
        effective=effective,
        inputs=(
            Var("opened_date", "date"),
            Var("check_date", "date"),
            Var("ovd_applied", "bool"),
        ),
        outputs=("operational",),
        readings=by_counting(required),
        provisos={"provided the account holder applies": "ovd_applied"},
        probes=lambda: [
            {
                "opened_date": o,
                "check_date": add_months(o, m) + dt.timedelta(days=d),
                "ovd_applied": v,
            }
            for o, _ in date_pairs([0], years=(2026, 2027))
            for m in (12, 24)
            for d in (-2, -1, 0, 1, 2)
            for v in (False, True)
        ],
        valid=lambda x: x["check_date"] >= x["opened_date"],
        edges=("opened_date->check_date",),
        omitted=(
            (
                "28(4)(vii): other periods the Central Government notifies: not "
                "known in advance"
            ),
        ),
    )


GRACE_FLOOR = dt.date(2026, 6, 30)


def low_risk_grace(effective: str, cite: str) -> Rule:
    """42(2): a low-risk individual whose KYC has fallen due keeps every
    transaction until one year after it fell due or 30 June 2026,
    whichever is later. Readings: the year's last day allowed, or one day
    shorter (the due date counted). 30 June 2026 is allowed in both."""

    def reading(counting: str) -> Reading:
        def required(x: dict[str, Any]) -> dict[str, Allowed]:
            if x["risk"] != "low" or x["kyc_updated"]:
                return {"transactions_allowed": ANYTHING}
            year_end = add_months(x["kyc_due_date"], 12)
            if counting == COUNTED:
                year_end -= dt.timedelta(days=1)
            floor = GRACE_FLOOR  # "up to" includes the day (GCA s. 9; A19 blind)
            if x["check_date"] <= max(year_end, floor):
                return {"transactions_allowed": exactly(True)}
            return {"transactions_allowed": ANYTHING}

        return required

    def probes() -> list[dict[str, Any]]:
        out = []
        for due, _ in date_pairs([0], years=(2025, 2026, 2027)):
            checks = [
                add_months(due, 12) + dt.timedelta(days=d) for d in (-2, -1, 0, 1, 2)
            ]
            checks += [GRACE_FLOOR + dt.timedelta(days=d) for d in (-1, 0, 1)]
            for on in checks:
                if on < due:
                    continue
                for risk in ("low", "medium"):
                    out.append(
                        {
                            "risk": risk,
                            "kyc_due_date": due,
                            "check_date": on,
                            "kyc_updated": False,
                        }
                    )
        return out

    return Rule(
        id="low-risk-grace",
        record="KYC-low-risk-grace",
        cite=cite,
        effective=effective,
        inputs=(
            Var("risk", "enum", ("low", "medium", "high")),
            Var("kyc_due_date", "date"),
            Var("check_date", "date"),
            Var("kyc_updated", "bool"),
        ),
        outputs=("transactions_allowed",),
        readings={
            "the year's last day allowed": reading(NOT_COUNTED),
            "the year one day shorter": reading(COUNTED),
        },
        provisos={"whichever is later": "kyc_due_date"},
        probes=probes,
        valid=lambda x: x["check_date"] >= x["kyc_due_date"],
        edges=("kyc_due_date->check_date",),
        omitted=(
            "individual customers only: the run is taken to be about one",
            "regular monitoring of these accounts: a process, not an outcome",
        ),
    )


NOT_EXECUTABLE = {
    "CC-29": "para 90 makes the KYC Directions binding on card issuers; it sets "
    "no value or outcome of its own. Its content is checked through the KYC rules.",
}


def _chain(versions: list[Rule]) -> list[Rule]:
    """Versions in date order, each in force until the day before the next."""
    versions = sorted(versions, key=lambda r: r.effective)
    out = []
    for rule_, nxt in zip(versions, versions[1:] + [None], strict=True):
        until = None
        if nxt is not None:
            until = (
                dt.date.fromisoformat(nxt.effective) - dt.timedelta(days=1)
            ).isoformat()
        out.append(replace(rule_, until=until))
    return out


def _versions() -> dict[str, list[Rule]]:
    pre = CC_2022_FROM
    books = [
        [
            card_activation(pre, f"{CC_2022}, para 6(a)(vi)"),
            card_activation(ANCHOR, f"{CC_2025}, para 11(6)"),
        ],
        [
            unsolicited_penalty(pre, f"{CC_2022}, para 6(a)(iv)"),
            unsolicited_penalty(ANCHOR, f"{CC_2025}, para 11(4)"),
        ],
        [
            over_limit(pre, f"{CC_2022}, para 6(b)(v)"),
            over_limit(ANCHOR, f"{CC_2025}, para 12(5)"),
        ],
        [
            closure_penalty(pre, f"{CC_2022}, para 8(a)", per="day"),
            closure_penalty(CC_2024_FROM, f"{CC_2024}, para 8(a)", per="calendar"),
            closure_penalty(ANCHOR, f"{CC_2025}, para 19", per="calendar"),
        ],
        [
            dormant_closure(pre, f"{CC_2022}, para 8(b)"),
            dormant_closure(ANCHOR, f"{CC_2025}, para 20"),
        ],
        [
            # The 2022 MD's FAQ (Q7) put 9(b)(ii) into effect on 2022-10-01.
            no_capitalisation("2022-10-01", f"{CC_2022}, para 9(b)(ii)"),
            no_capitalisation(ANCHOR, f"{CC_2025}, para 23(2)"),
        ],
        [
            late_charge(pre, f"{CC_2022}, para 9(b)(v)"),
            late_charge(ANCHOR, f"{CC_2025}, para 23(5)"),
            late_charge("2027-04-01", f"{CC_2026}, para 23(5)", source="secondary"),
        ],
        [
            interest_base(CC_2024_FROM, f"{CC_2024}, para 9(b)(vi)"),
            interest_base(ANCHOR, f"{CC_2025}, para 23(6)"),
        ],
        [
            charge_change_notice(pre, f"{CC_2022}, para 9(b)(vi)"),
            charge_change_notice(CC_2024_FROM, f"{CC_2024}, para 9(b)(vii)"),
            charge_change_notice(ANCHOR, f"{CC_2025}, para 23(7)"),
        ],
        [
            interest_free_period(pre, f"{CC_2022}, para 10(a)"),
            interest_free_period(ANCHOR, f"{CC_2025}, para 24"),
        ],
        [
            bill_dispute(pre, f"{CC_2022}, para 10(b)"),
            bill_dispute(ANCHOR, f"{CC_2025}, para 25"),
        ],
        [
            refund_cutoff(pre, f"{CC_2022}, para 10(f)"),
            refund_cutoff(CC_2024_FROM, f"{CC_2024}, para 10(h)"),
            refund_cutoff(ANCHOR, f"{CC_2025}, para 31"),
        ],
        [
            total_amount_due(CC_2024_FROM, f"{CC_2024}, para 3(a)(xxi)"),
            total_amount_due(ANCHOR, f"{CC_2025}, para 5(21)"),
        ],
        [
            grievance(pre, f"{CC_2022}, para 26(c)", period="one month"),
            grievance(CC_2024_FROM, f"{CC_2024}, para 26(c)", period="30 days"),
            grievance(ANCHOR, f"{CC_2025}, para 85", period="30 days"),
        ],
        [
            cic_update(pre, f"{CC_2022}, para 12(b)"),
            cic_update(ANCHOR, f"{CC_2025}, para 36"),
        ],
        [
            # Earliest pinned text: the 2016 MD consolidated through 2018-07-12.
            kyc_periodic("2018-07-12", f"{KYC_2016}, para 38"),
            kyc_periodic(ANCHOR, f"{KYC_2025}, para 42(1)"),
        ],
        [
            # Earliest pinned text (2018-07-12), as for every KYC rule: the
            # 2016 issue itself is not pinned (A3).
            bo_partnership("2018-07-12", f"{KYC_2016}, sec 3(a)(iv)(b)"),
            bo_partnership(
                "2023-10-17", f"{KYC_2016} as amended 2023-10-17, sec 3(a)(iv)(b)"
            ),
            bo_partnership(ANCHOR, f"{KYC_2025}, para 5(iv)(b)"),
        ],
        [
            ckycr_update("2018-07-12", f"{KYC_2016}, para 56(h)", deadline=False),
            ckycr_update(
                "2024-11-06",
                f"{KYC_2016} as amended 2024-11-06, para 56(h)",
                deadline=True,
            ),
            ckycr_update(ANCHOR, f"{KYC_2025}, para 65(8)", deadline=True),
        ],
        [
            # Earliest pinned text (2018-07-12) lists five OVDs; proof of
            # possession of Aadhaar was inserted on 2019-05-29.
            ovd_list(
                "2018-07-12",
                f"{KYC_2016}, sec 3(a)(xiv)",
                tuple(d for d in OVD_DOCUMENTS if d != "aadhaar-possession-proof"),
            ),
            ovd_list(
                "2019-05-29",
                f"{KYC_2016} as amended 2019-05-29, sec 3(a)(xiv)",
                OVD_DOCUMENTS,
            ),
            ovd_list(ANCHOR, f"{KYC_2025}, para 5(xiv)", OVD_DOCUMENTS),
        ],
        [sanctions_screening(ANCHOR, f"{KYC_2025}, para 56")],
        # A17. 65(2) is also 56(b) of the 2016 MD's last consolidation, with no
        # footnote dating it; the 2018 text has no deadline. Only the 2025
        # text dates it.
        [ckycr_upload(ANCHOR, f"{KYC_2025}, para 65(2)")],
        [
            stale_instrument("2018-07-12", f"{KYC_2016}, para 59"),
            stale_instrument(ANCHOR, f"{KYC_2025}, para 67"),
        ],
        [
            terms_change_notice(pre, f"{CC_2022}, para 24(f)"),
            terms_change_notice(ANCHOR, f"{CC_2025}, para 79"),
        ],
        # A19: the KYC accounts set, from the 2025 text only.
        [otp_balance_cap(ANCHOR, f"{KYC_2025}, para 25(3)")],
        [otp_credit_cap(ANCHOR, f"{KYC_2025}, para 25(4)")],
        [otp_one_year(ANCHOR, f"{KYC_2025}, para 25(6)")],
        [small_account_limits(ANCHOR, f"{KYC_2025}, para 28(1)")],
        [small_account_period(ANCHOR, f"{KYC_2025}, para 28(4)(v)")],
        [low_risk_grace(ANCHOR, f"{KYC_2025}, para 42(2)")],
    ]
    return {versions[0].id: _chain(versions) for versions in books}


VERSIONS: dict[str, list[Rule]] = _versions()


def rule(rule_id: str, on: str | None = None) -> Rule:
    """The version of ``rule_id`` in force on ``on`` (ISO date), or on
    :data:`ANCHOR` when no date is given. LookupError before its first
    known version."""
    on = on or ANCHOR
    for version in VERSIONS[rule_id]:
        if version.in_force(on):
            return version
    raise LookupError(f"no version of {rule_id} known on {on}")


RULES: dict[str, Rule] = {rule_id: rule(rule_id) for rule_id in VERSIONS}
