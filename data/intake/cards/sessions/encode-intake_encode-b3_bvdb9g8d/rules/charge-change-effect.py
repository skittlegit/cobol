from rulekit import Rule, Var, at_least

import calendar
from datetime import date, timedelta


def _month_later(day):
    """The same day of the next month, or that month's last day if it has no
    such day."""
    year, month = (day.year + 1, 1) if day.month == 12 else (day.year, day.month + 1)
    last = calendar.monthrange(year, month)[1]
    return date(year, month, min(day.day, last))


def _calendar_month(x):
    return {"effective_date": at_least(_month_later(x["notice_date"]))}


def _clear_calendar_month(x):
    return {
        "effective_date": at_least(_month_later(x["notice_date"]) + timedelta(days=1))
    }


def _thirty_days(x):
    return {"effective_date": at_least(x["notice_date"] + timedelta(days=30))}


def _probes():
    # The only input is the notice date: months of 28, 29, 30 and 31 days, and
    # month ends with no matching day in the next month.
    return [
        {"notice_date": notice}
        for notice in (
            date(2025, 11, 28),
            date(2025, 12, 1),
            date(2025, 12, 31),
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
            date(2028, 1, 29),
            date(2028, 1, 30),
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
            "one calendar month, effective from the same day of the next "
            "month": _calendar_month,
            "one clear calendar month, the day of notice not "
            "counted": _clear_calendar_month,
            "one month is thirty days": _thirty_days,
        },
        probes=_probes,
        notes=(
            "Notice longer than a month is allowed. Every reading puts the "
            "effective date after the notice, as prospective effect requires."
        ),
    )
]
