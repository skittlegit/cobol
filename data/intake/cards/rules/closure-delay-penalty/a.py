from rulekit import Rule, Var, at_least

from datetime import date, timedelta
from decimal import Decimal

PER_DAY = Decimal("500")


def _reading(closure_day_counts):
    def read(x):
        if x["dues_unpaid"] > 0:
            return {}
        days = (x["closure_date"] - x["closure_due_date"]).days
        if not closure_day_counts:
            days -= 1
        if days <= 0:
            return {}
        return {"penalty": at_least(PER_DAY * days)}

    return read


def _probes():
    return [
        {
            "closure_due_date": due,
            "closure_date": due + timedelta(days=days),
            "dues_unpaid": Decimal(dues),
        }
        for due in (date(2026, 3, 10), date(2026, 2, 27), date(2026, 12, 31))
        for days in (-1, 0, 1, 2, 3, 7, 30)
        for dues in ("0", "0.01", "1000.00")
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="closure-delay-penalty",
        record="19#5",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 19"
        ),
        effective="2025-11-28",
        inputs=(
            Var("closure_due_date", "date"),
            Var("closure_date", "date"),
            Var("dues_unpaid", "amount"),
        ),
        outputs=("penalty",),
        readings={
            "the day of closure is itself a day of delay": _reading(True),
            "delay runs up to the day of closure, which is not counted": _reading(False),
        },
        probes=_probes,
        valid=lambda x: x["dues_unpaid"] >= 0,
        source="primary",
        notes=(
            "The penalty is a floor: paying more, or paying where there is an "
            "outstanding amount or no delay, is kinder and allowed."
        ),
        edges=("closure_due_date->closure_date",),
    )
]
