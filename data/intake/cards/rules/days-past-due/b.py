from datetime import date, timedelta

from rulekit import Rule, Var, at_most, exactly


def _reading(due_date_counts):
    def reading(x):
        if not x["account_past_due"]:
            # An account that is not past due has no days past due.
            return {"days_past_due": at_most(0)}
        days = (x["as_of_date"] - x["payment_due_date"]).days
        return {"days_past_due": exactly(days + 1 if due_date_counts else days)}

    return reading


def probes():
    cases = []
    for due in (date(2026, 1, 15), date(2028, 2, 27)):
        # around the due date and the three days of paragraph 23(5)
        for days in (0, 1, 2, 3, 4, 5, 30, 31, 90, 91):
            for past_due in (True, False):
                cases.append(
                    {
                        "payment_due_date": due,
                        "as_of_date": due + timedelta(days=days),
                        "account_past_due": past_due,
                    }
                )
        cases.append(
            {
                "payment_due_date": due,
                "as_of_date": due - timedelta(days=1),
                "account_past_due": False,
            }
        )
    return cases


def valid(x):
    return not x["account_past_due"] or x["as_of_date"] >= x["payment_due_date"]


VERSIONS = [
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
            "day_after_due_date_is_day_1": _reading(due_date_counts=False),
            "due_date_is_day_1": _reading(due_date_counts=True),
        },
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "The count is exact, not a ceiling: the text says it shall be computed "
            "from the due date, so leaving out the three days is not allowed."
        ),
    )
]
