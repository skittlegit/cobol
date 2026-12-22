"""The day from which late payment charges are computed."""

from datetime import date, timedelta

from rulekit import Rule, Var, at_least


def _from_due_date(x):
    return {"late_charge_start_date": at_least(x["payment_due_date"])}


def _from_day_after(x):
    return {
        "late_charge_start_date": at_least(x["payment_due_date"] + timedelta(days=1))
    }


def _probes():
    return [
        {"payment_due_date": due}
        for due in (
            date(2026, 1, 15),
            date(2026, 1, 31),
            date(2026, 2, 27),
            date(2026, 2, 28),
            date(2026, 4, 30),
            date(2026, 12, 31),
            date(2028, 2, 28),
            date(2028, 2, 29),
        )
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="late-charge-start",
        record="23#15",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 23(5)"
        ),
        effective="2025-11-28",
        inputs=(Var("payment_due_date", "date"),),
        outputs=("late_charge_start_date",),
        readings={
            "'from the payment due date' includes the due date": _from_due_date,
            "'from the payment due date' starts on the day after it": _from_day_after,
        },
        probes=_probes,
        source="primary",
        notes="A later start charges the customer less, so it is allowed.",
    )
]
