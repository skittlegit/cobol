"""Reporting an account as past due to credit information companies."""

from datetime import date, timedelta

from rulekit import ANYTHING, Rule, Var, exactly


def _reading(first_day_offset):
    """Reporting is allowed from the due date plus this many days, while the
    account is past due. Not reporting is always allowed."""

    def reading(x):
        first_day = x["payment_due_date"] + timedelta(days=first_day_offset)
        if x["account_past_due"] and x["as_of_date"] >= first_day:
            return {"reported_past_due": ANYTHING}
        return {"reported_past_due": exactly(False)}

    return reading


def _valid(x):
    # An account cannot be past due on this statement before its due date.
    return not (x["account_past_due"] and x["as_of_date"] < x["payment_due_date"])


def _probes():
    cases = []
    for due in (date(2026, 1, 15), date(2026, 2, 26), date(2026, 12, 30)):
        for offset in (-1, 0, 1, 2, 3, 4, 5, 30):
            for past_due in (True, False):
                x = {
                    "payment_due_date": due,
                    "as_of_date": due + timedelta(days=offset),
                    "account_past_due": past_due,
                }
                if _valid(x):
                    cases.append(x)
    return cases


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
            "the day after the due date is day 1 past due, so day 4 is due date + 4": (
                _reading(4)
            ),
            "the due date itself is day 1 past due, so day 4 is due date + 3": (
                _reading(3)
            ),
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "'Only when' limits reporting; it is not read as a duty to report "
            "once the three days have passed."
        ),
    )
]
