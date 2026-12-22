from rulekit import ANYTHING, Rule, Var, exactly

from datetime import date, timedelta


def _reading(first_day_counted):
    """Days past due on the as-of date, with the due date itself counted as
    day `first_day_counted` (0 or 1)."""

    def read(x):
        days = (x["as_of_date"] - x["payment_due_date"]).days + first_day_counted
        if x["account_past_due"] and days > 3:
            return {"late_charge_levied": ANYTHING}
        return {"late_charge_levied": exactly(False)}

    return read


def _probes():
    cases = []
    # An ordinary due date, a month end, and a leap February.
    for due in (date(2026, 1, 10), date(2026, 1, 30), date(2028, 2, 27)):
        for days in (0, 1, 2, 3, 4, 5, 30):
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


def _valid(x):
    # An account cannot be past due before its payment due date.
    return not (x["account_past_due"] and x["as_of_date"] < x["payment_due_date"])


VERSIONS: list[Rule] = [
    Rule(
        id="late-charge-levy",
        record="23#14",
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
        outputs=("late_charge_levied",),
        readings={
            "the day after the due date is day one past due": _reading(0),
            "the due date itself is day one past due": _reading(1),
        },
        probes=_probes,
        valid=_valid,
        omitted=(
            "Reporting to credit information companies: encoded in past-due-reporting.",
            "Day from which the charge is computed: encoded in late-charge-start.",
        ),
        notes="'Only when' limits the levy; waiving the charge is always allowed.",
    )
]
