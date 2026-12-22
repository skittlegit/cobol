from rulekit import Allowed, Rule, Var, at_most

from decimal import Decimal
from itertools import product


def nothing_yet_or_all(outstanding):
    """Zero means still pending, which working_days_taken then judges."""
    return Allowed(
        lambda amount: amount == 0 or amount >= outstanding,
        f"0 (still pending) or >= {outstanding}",
    )


def make_reading(receipt_day_counts, agreement_replaces):
    def reading(x):
        if not x["request_made"] or x["credit_outstanding"] <= 0:
            return {}
        limit = 3
        if (
            agreement_replaces
            and x["liability_with_business"]
            and x["timeframe_agreed"]
            and x["agreed_working_days"] is not None
        ):
            limit = x["agreed_working_days"]
        if receipt_day_counts:
            limit = max(limit - 1, 0)
        return {
            "amount_reversed": nothing_yet_or_all(x["credit_outstanding"]),
            "working_days_taken": at_most(limit),
        }

    return reading


READINGS = {
    f"{count}; {agreement}": make_reading(counts, replaces)
    for (count, counts), (agreement, replaces) in product(
        (
            ("working days counted from the day after receipt", False),
            ("the day of receipt is the first working day", True),
        ),
        (
            ("a business agreement replaces the three days", True),
            ("a business agreement does not cover reversal on request", False),
        ),
    )
}


def probes():
    base = {
        "request_made": True,
        "credit_outstanding": Decimal("2500"),
        "liability_with_business": False,
        "timeframe_agreed": False,
        "agreed_working_days": 0,
    }
    out = []
    for requested in (True, False):
        # either side of zero, of one percent of a small limit and of Rs 5000:
        # the duty holds whatever the cut-off
        for amount in ("0", "0.01", "1", "2500", "4999.99", "5000", "5000.01", "80000"):
            out.append(
                {
                    **base,
                    "request_made": requested,
                    "credit_outstanding": Decimal(amount),
                }
            )
    for liable in (True, False):
        out.append({**base, "liability_with_business": liable})
        for days in (1, 2, 3, 4, 5, 10):
            out.append(
                {
                    **base,
                    "liability_with_business": liable,
                    "timeframe_agreed": True,
                    "agreed_working_days": days,
                }
            )
    return out


def valid(x):
    if x["credit_outstanding"] < 0:
        return False
    if x["timeframe_agreed"]:
        return x["agreed_working_days"] is not None and x["agreed_working_days"] >= 0
    return True


VERSIONS: list[Rule] = [
    Rule(
        id="credit-reversal-request",
        record="31#4",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 31 (with paragraph 32)"
        ),
        effective="2025-11-28",
        inputs=(
            Var("request_made", "bool"),
            Var("credit_outstanding", "amount"),
            Var("liability_with_business", "bool"),
            Var("timeframe_agreed", "bool"),
            Var("agreed_working_days", "int"),
        ),
        outputs=("amount_reversed", "working_days_taken"),
        readings=READINGS,
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "working_days_taken runs to the day of looking when nothing has been "
            "reversed, so its limit catches both a late reversal and a missing "
            "one. A reversal of only part of the outstanding credit is a breach."
        ),
    )
]
