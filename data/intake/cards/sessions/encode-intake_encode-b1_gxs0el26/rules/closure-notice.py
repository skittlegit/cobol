from rulekit import Allowed, Rule, Var, exactly

from datetime import date, timedelta
from itertools import product


def make_reading(most_days):
    def reading(x):
        if not x["account_closed"]:
            return {}
        first = x["closure_date"]
        last = first + timedelta(days=most_days)
        return {
            "notice_sent": exactly(True),
            "notice_date": Allowed(
                lambda value: first <= value <= last, f"from {first} to {last}"
            ),
        }

    return reading


def probes():
    closure_dates = (
        date(2025, 11, 28),
        date(2025, 12, 31),
        date(2026, 1, 9),  # a Friday
        date(2026, 1, 10),  # a Saturday
        date(2028, 2, 28),
    )
    return [
        {"account_closed": closed, "closure_date": closure_date}
        for closed, closure_date in product((True, False), closure_dates)
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="closure-notice",
        record="19#2",
        cite=(
            "Paragraph 19, RBI (Commercial Banks - Credit Cards and Debit Cards: "
            "Issuance and Conduct) Directions, 2025"
        ),
        effective="2025-11-28",
        inputs=(
            Var("account_closed", "bool"),
            Var("closure_date", "date"),
        ),
        outputs=("notice_sent", "notice_date"),
        readings={
            "immediately means on the day of closure": make_reading(0),
            "immediately means by the day after closure": make_reading(1),
        },
        probes=probes,
        source="primary",
        notes=(
            "The notice follows the closure, so one dated before it does not count. "
            "The text says nothing about notices for a card that is not closed."
        ),
    )
]
