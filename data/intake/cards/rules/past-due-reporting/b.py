from rulekit import ANYTHING, Rule, Var, exactly

from datetime import date, timedelta


def _reading(first_day_counted):
    """Days past due on the as-of date, with the due date itself counted as
    day `first_day_counted` (0 or 1)."""

    def read(x):
        days = (x["as_of_date"] - x["payment_due_date"]).days + first_day_counted
        if x["account_past_due"] and days > 3:
            return {"reported_past_due": ANYTHING}
        return {"reported_past_due": exactly(False)}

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
        id="past-due-reporting",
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
        outputs=("reported_past_due",),
        readings={
            "the day after the due date is day one past due": _reading(0),
            "the due date itself is day one past due": _reading(1),
        },
        probes=_probes,
        valid=_valid,
        omitted=("Levy of penal charges: encoded in late-charge-levy.",),
        notes=(
            "'Only when' limits reporting; not reporting an account is never a "
            "breach of this clause."
        ),
    )
]
