from rulekit import Allowed, Rule, Var, exactly

import calendar
from datetime import date, timedelta
from typing import Any

MONTHS = 3
COVERED = ("cheque", "draft", "pay_order", "bankers_cheque")
NOT_COVERED = ("bill_of_exchange", "promissory_note")


def _add_months(day: date, months: int) -> date:
    """The same day of the month, or the month's last day if it has no such day."""
    index = day.year * 12 + (day.month - 1) + months
    year, month = index // 12, index % 12 + 1
    last = calendar.monthrange(year, month)[1]
    return date(year, month, min(day.day, last))


def _last_day(dated: date, first_day_counts: bool) -> date:
    """Last day on which the instrument is presented within the period."""
    matching = _add_months(dated, MONTHS)
    return matching - timedelta(days=1) if first_day_counts else matching


def _reading(first_day_counts: bool):
    def reading(x: dict[str, Any]) -> dict[str, Allowed]:
        if x["instrument_type"] not in COVERED:
            return {}
        last = _last_day(x["instrument_date"], first_day_counts)
        if x["presentation_date"] > last:
            return {"payment_made": exactly(False)}
        # The text does not oblige the bank to pay an instrument presented in time.
        return {}

    return reading


def _probes() -> list[dict[str, Any]]:
    cases = []

    def add(kind: str, dated: date, presented: date) -> None:
        cases.append({
            "instrument_type": kind,
            "instrument_date": dated,
            "presentation_date": presented,
        })

    # Ordinary dates, month ends with and without a matching day, year ends
    # and a leap February.
    dates = (
        date(2025, 11, 28),
        date(2025, 11, 30),
        date(2025, 12, 1),
        date(2025, 12, 31),
        date(2026, 1, 15),
        date(2026, 1, 31),
        date(2026, 2, 28),
        date(2026, 3, 1),
        date(2027, 11, 29),
        date(2027, 11, 30),
    )
    for kind in COVERED + NOT_COVERED:
        for dated in dates:
            end = _add_months(dated, MONTHS)
            for offset in (-2, -1, 0, 1, 2, 3, 4):
                add(kind, dated, end + timedelta(days=offset))
        add(kind, date(2026, 1, 15), date(2026, 1, 15))
        add(kind, date(2026, 1, 15), date(2026, 7, 15))
        add(kind, date(2026, 1, 15), date(2026, 7, 16))
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="instrument-payment",
        record="67#1",
        cite="RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
             "paragraph 67",
        effective="2025-11-28",
        inputs=(
            Var("instrument_type", "enum",
                ("bankers_cheque", "bill_of_exchange", "cheque", "draft",
                 "pay_order", "promissory_note")),
            Var("instrument_date", "date"),
            Var("presentation_date", "date"),
        ),
        outputs=("payment_made",),
        readings={
            "three calendar months ending on the matching date, which is "
            "itself in time": _reading(first_day_counts=False),
            "the instrument's date is the first day, so the three months end "
            "the day before the matching date": _reading(first_day_counts=True),
        },
        probes=_probes,
        source="primary",
        notes="Where the third month has no matching day, the period ends on "
              "that month's last day.",
    )
]
