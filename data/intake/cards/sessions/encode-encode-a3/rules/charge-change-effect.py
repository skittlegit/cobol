"""The earliest day a change in charges may take effect."""

import calendar
from datetime import date, timedelta

from rulekit import Rule, Var, at_least


def _next_month(day):
    """Year and month after the one the day is in."""
    return (day.year + 1, 1) if day.month == 12 else (day.year, day.month + 1)


def _month_later_clamped(day):
    """Same day of the next month, or that month's last day if it has none."""
    year, month = _next_month(day)
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def _month_later_rolled(day):
    """Same day of the next month, or the first of the month after if none."""
    year, month = _next_month(day)
    last = calendar.monthrange(year, month)[1]
    if day.day <= last:
        return date(year, month, day.day)
    return date(year, month, last) + timedelta(days=1)


def _clamped(x):
    return {"effective_date": at_least(_month_later_clamped(x["notice_date"]))}


def _rolled(x):
    return {"effective_date": at_least(_month_later_rolled(x["notice_date"]))}


def _clear_month(x):
    first_day = _month_later_clamped(x["notice_date"]) + timedelta(days=1)
    return {"effective_date": at_least(first_day)}


def _thirty_days(x):
    return {"effective_date": at_least(x["notice_date"] + timedelta(days=30))}


def _probes():
    return [
        {"notice_date": notice}
        for notice in (
            date(2026, 1, 1),
            date(2026, 1, 15),
            date(2026, 1, 28),
            date(2026, 1, 29),
            date(2026, 1, 30),
            date(2026, 1, 31),
            date(2026, 2, 1),
            date(2026, 2, 28),
            date(2026, 3, 31),
            date(2026, 4, 15),
            date(2026, 4, 30),
            date(2026, 7, 31),
            date(2026, 12, 1),
            date(2026, 12, 31),
            date(2028, 1, 29),
            date(2028, 1, 30),
            date(2028, 1, 31),
            date(2028, 2, 29),
        )
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="charge-change-effect",
        record="23#20",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 23(7)"
        ),
        effective="2025-11-28",
        inputs=(Var("notice_date", "date"),),
        outputs=("effective_date",),
        readings={
            "calendar month: from the same day of the next month, or its last day "
            "if it has no such day": _clamped,
            "calendar month: from the same day of the next month, or the first of "
            "the month after if it has no such day": _rolled,
            "a clear calendar month between the notice and the change": _clear_month,
            "a month is 30 days": _thirty_days,
        },
        probes=_probes,
        source="primary",
        notes="Every reading also puts the change after the notice (prospective).",
    )
]
