from rulekit import Rule, Var, at_least

from datetime import date, timedelta
from decimal import Decimal
from itertools import product

PER_DAY = Decimal("500")


def make_reading(closure_day_counts):
    def reading(x):
        days = (x["closure_date"] - x["closure_due_date"]).days
        if not closure_day_counts:
            days -= 1
        if days <= 0 or x["dues_unpaid"] > 0:
            return {}
        return {"penalty": at_least(PER_DAY * days)}

    return reading


def probes():
    due_dates = (
        date(2025, 12, 31),
        date(2026, 1, 9),  # a Friday: the delay runs over a weekend
        date(2028, 2, 28),
    )
    return [
        {
            "closure_due_date": due,
            "closure_date": due + timedelta(days=days),
            "dues_unpaid": Decimal(dues),
        }
        for due, days, dues in product(
            due_dates, (-1, 0, 1, 2, 3, 4, 31), ("0", "0.01", "1000.00")
        )
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="closure-delay-penalty",
        record="19#5",
        cite=(
            "Paragraph 19, RBI (Commercial Banks - Credit Cards and Debit Cards: "
            "Issuance and Conduct) Directions, 2025"
        ),
        effective="2025-11-28",
        inputs=(
            Var("closure_due_date", "date"),
            Var("closure_date", "date"),
            Var("dues_unpaid", "amount"),
        ),
        outputs=("penalty",),
        readings={
            "the day of closure is a day of delay": make_reading(True),
            "delay ends the day before the closure": make_reading(False),
        },
        probes=probes,
        valid=lambda x: x["dues_unpaid"] >= 0,
        source="primary",
        notes=(
            "Any amount outstanding takes the penalty away. Paying more than the "
            "text demands, or paying when nothing is due, is allowed."
        ),
    )
]
