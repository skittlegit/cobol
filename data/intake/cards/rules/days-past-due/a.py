from datetime import date, timedelta

from rulekit import Rule, Var, exactly


def reading(due_date_counts_as):
    def read(x):
        if not x["account_past_due"]:
            return {}
        elapsed = (x["as_of_date"] - x["payment_due_date"]).days
        return {"days_past_due": exactly(elapsed + due_date_counts_as)}

    return read


def valid(x):
    # An account cannot be past due before the payment due date.
    return not x["account_past_due"] or x["as_of_date"] >= x["payment_due_date"]


def probes():
    cases = [
        {
            "payment_due_date": due,
            "as_of_date": due + timedelta(days=days),
            "account_past_due": past_due,
        }
        for due in (date(2026, 1, 31), date(2028, 2, 27))
        for days in (-1, 0, 1, 2, 3, 4, 5, 30, 90)
        for past_due in (True, False)
    ]
    return [x for x in cases if valid(x)]


VERSIONS: list[Rule] = [
    Rule(
        id="days-past-due",
        record="23#15",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 23(5)"
        ),
        effective="2025-11-28",
        inputs=(
            Var("payment_due_date", "date"),
            Var("as_of_date", "date"),
            Var("account_past_due", "bool"),
        ),
        outputs=("days_past_due",),
        readings={
            "the day after the due date is day one": reading(0),
            "the due date itself is day one": reading(1),
        },
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "The count is fixed, not capped: 'however' rules out starting it later, "
            "such as after the three days before an account may be reported."
        ),
    )
]
