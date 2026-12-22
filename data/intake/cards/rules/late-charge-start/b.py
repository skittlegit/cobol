from rulekit import Rule, Var, at_least

from datetime import date, timedelta


def _from_due_date(x):
    return {"late_charge_start_date": at_least(x["payment_due_date"])}


def _from_day_after(x):
    return {
        "late_charge_start_date": at_least(x["payment_due_date"] + timedelta(days=1))
    }


def _probes():
    # The only input is the due date: ordinary days, and days whose following
    # day falls in another month or year.
    return [
        {"payment_due_date": due}
        for due in (
            date(2025, 11, 28),
            date(2025, 12, 31),
            date(2026, 1, 10),
            date(2026, 1, 31),
            date(2026, 2, 28),
            date(2026, 4, 30),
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
            "computed from the due date, that day included": _from_due_date,
            "computed from the due date, that day excluded": _from_day_after,
        },
        probes=_probes,
        omitted=(
            "Count of days past due: encoded in past-due-reporting and "
            "late-charge-levy.",
        ),
        notes="A later start costs the customer less, so only an earlier one is barred.",
    )
]
