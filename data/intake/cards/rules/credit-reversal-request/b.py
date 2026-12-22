from rulekit import Allowed, Rule, Var, at_most

from decimal import Decimal


def _nothing_yet_or_all(outstanding):
    # Zero is a reversal still to come; working_days_taken says if it is late.
    return Allowed(
        lambda value: value == 0 or value >= outstanding,
        f"0 (not reversed yet) or >= {outstanding}",
    )


def _reading(receipt_day_counts, agreement_replaces):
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
            "amount_reversed": _nothing_yet_or_all(x["credit_outstanding"]),
            "working_days_taken": at_most(limit),
        }

    return reading


def _probes():
    def case(
        request=True, outstanding="2000", business=False, agreed=False, days=0
    ):
        return {
            "request_made": request,
            "credit_outstanding": Decimal(outstanding),
            "liability_with_business": business,
            "timeframe_agreed": agreed,
            "agreed_working_days": days,
        }

    cases = [
        case(),
        case(request=False),
        case(outstanding="0"),
        case(outstanding="0.01"),
        case(outstanding="100"),
        case(outstanding="5000"),
        case(outstanding="5000.01"),
        case(outstanding="75000"),
        case(business=True),
        case(request=False, business=True, agreed=True, days=10),
    ]
    for days in (1, 2, 3, 4, 10):
        cases.append(case(business=True, agreed=True, days=days))
        cases.append(case(business=False, agreed=True, days=days))
    return cases


def _valid(x):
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
        readings={
            "working days counted from the day after receipt; "
            "a paragraph 32 agreement covers a reversal on request": _reading(False, True),
            "working days counted from the day after receipt; "
            "a paragraph 32 agreement does not cover a reversal on request": _reading(
                False, False
            ),
            "day of receipt is the first working day; "
            "a paragraph 32 agreement covers a reversal on request": _reading(True, True),
            "day of receipt is the first working day; "
            "a paragraph 32 agreement does not cover a reversal on request": _reading(
                True, False
            ),
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "The request is for the credit amount outstanding, so a reversal of "
            "only part of it does not meet the rule."
        ),
    )
]
