"""The rule template: what a clause requires, computed, never asserted per finding.

The rules themselves are in regulation packs (:mod:`packs`), one file per
rule, which import this module as ``rulekit``.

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

Each rule has versions by effective date; :func:`packs.rule` picks the one in
force on a date. A version read only in a secondary source has
``source="secondary"`` and produces no proven findings; nor does one that its
pack has not had approved (``source="unapproved"``).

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
    record: str  # clause record in the pack's clauses.jsonl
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
    source: str = "primary"  # or "secondary", "unapproved": no proven findings
    until: str | None = None  # last day in force; None while current
    notes: str = ""
    # What the classifier may move to find where an outcome flips (A19): an
    # input with numeric marks, or "start->end", two dates a period runs
    # between. Rules before A19 have none, so their classes do not change.
    edges: tuple[str, ...] = ()
    # The versions before this one, set when a pack chains them.
    earlier: tuple[Rule, ...] = field(default=(), repr=False, compare=False)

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


def dec(value: str | int) -> Decimal:
    return Decimal(str(value))


def cent_up(value: Decimal) -> Decimal:
    return value.quantize(dec("0.01"), rounding=ROUND_CEILING)


def cent_down(value: Decimal) -> Decimal:
    return value.quantize(dec("0.01"), rounding=ROUND_FLOOR)


def around(values: Iterable[Decimal], step: Decimal) -> list[Decimal]:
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


def weekend_layout(start: int, days: int) -> list[bool]:
    """Which of ``days`` consecutive days are Saturdays or Sundays, the first
    being weekday ``start`` (0 Monday ... 6 Sunday)."""
    return [(start + i) % 7 >= 5 for i in range(days)]


CENT = dec("0.01")


def amounts_around(*marks: Decimal) -> list[Decimal]:
    return sorted({m + d for m in marks for d in (-CENT, 0, CENT) if m + d >= 0})


# ----------------------------------------------------------------- versions


def chain(versions: list[Rule]) -> list[Rule]:
    """Versions in date order, each in force until the day before the next."""
    versions = sorted(versions, key=lambda r: r.effective)
    out = []
    for rule_, nxt in zip(versions, versions[1:] + [None], strict=True):
        until = None
        if nxt is not None:
            until = (
                dt.date.fromisoformat(nxt.effective) - dt.timedelta(days=1)
            ).isoformat()
        out.append(replace(rule_, until=until, earlier=tuple(out)))
    return out
