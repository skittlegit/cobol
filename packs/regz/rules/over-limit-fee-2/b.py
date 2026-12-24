from rulekit import Allowed, Rule, Var, at_most

from decimal import Decimal
from itertools import product
from typing import Any

D = Decimal

CAUSES = (
    "transaction_alone",
    "transaction_and_other_causes",
    "unreplenished_credit_alone",
    "plan_charges_this_cycle_alone",
    "plan_charges_earlier_cycle_alone",
    "non_plan_charges_alone",
)


def _most_fees(x: dict[str, Any], either_due_date_enough: bool) -> int:
    # (j)(1)(i): only if the limit was exceeded during the cycle.
    if not x["limit_exceeded"]:
        return 0
    # (j)(2) and (j)(4). Charges from an earlier cycle, or not part of the
    # plan, are outside (j)(4).
    if x["over_limit_cause"] in (
        "unreplenished_credit_alone",
        "plan_charges_this_cycle_alone",
    ):
        return 0

    limit = x["credit_limit"]
    last_below = x["balance_last_due_date"] < limit
    previous_below = x["balance_previous_due_date"] < limit
    new_last = x["new_transaction_last_cycle"]
    new_previous = x["new_transaction_previous_cycle"]

    # Comment 56(j)-2.ii: from the second cycle on, no fee for the same
    # transaction once the balance is below the limit by this due date.
    if x["earlier_fee_cycles"] >= 1 and last_below and not new_last:
        return 0

    # (j)(1)(i) and (ii): no fourth cycle for the same transaction.
    if x["earlier_fee_cycles"] >= 3 and not new_last and not new_previous:
        if either_due_date_enough:
            not_reduced = not last_below or not previous_below
        else:
            not_reduced = not last_below and not previous_below
        if not_reduced:
            return 0
    return 1


def _over_at_both(x: dict[str, Any]) -> dict[str, Allowed]:
    return {"fees_imposed": at_most(_most_fees(x, False))}


def _over_at_either(x: dict[str, Any]) -> dict[str, Allowed]:
    return {"fees_imposed": at_most(_most_fees(x, True))}


def _valid(x: dict[str, Any]) -> bool:
    if x["earlier_fee_cycles"] < 0 or x["credit_limit"] < 0:
        return False
    # An over-the-limit transaction in the cycle puts the account over the limit.
    if x["new_transaction_last_cycle"] and not x["limit_exceeded"]:
        return False
    return True


BASE: dict[str, Any] = {
    "limit_exceeded": True,
    "over_limit_cause": "transaction_alone",
    "earlier_fee_cycles": 0,
    "credit_limit": D("1000.00"),
    "balance_last_due_date": D("1100.00"),
    "balance_previous_due_date": D("1100.00"),
    "new_transaction_last_cycle": False,
    "new_transaction_previous_cycle": False,
}


def _probes() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = [dict(BASE)]
    around = (D("999.99"), D("1000.00"), D("1000.01"))
    for earlier, last, previous, new_last, new_previous in product(
        (0, 1, 2, 3, 4), around, around, (False, True), (False, True)
    ):
        out.append(
            {
                **BASE,
                "earlier_fee_cycles": earlier,
                "balance_last_due_date": last,
                "balance_previous_due_date": previous,
                "new_transaction_last_cycle": new_last,
                "new_transaction_previous_cycle": new_previous,
            }
        )
    for exceeded, cause, earlier in product((True, False), CAUSES, (0, 2, 3)):
        out.append(
            {
                **BASE,
                "limit_exceeded": exceeded,
                "over_limit_cause": cause,
                "earlier_fee_cycles": earlier,
            }
        )
    out.append(
        {
            **BASE,
            "limit_exceeded": False,
            "balance_last_due_date": D("900.00"),
            "balance_previous_due_date": D("900.00"),
        }
    )
    return out


VERSIONS: list[Rule] = [
    Rule(
        id="over-limit-fee-2",
        record="1026.56(j)(1)(i)#1",
        cite="12 CFR 1026.56(j)(1)(i), (j)(1)(ii), (j)(2), (j)(4)",
        effective="2026-12-18",
        inputs=(
            Var("limit_exceeded", "bool"),
            Var("over_limit_cause", "enum", CAUSES),
            Var("earlier_fee_cycles", "int"),
            Var("credit_limit", "amount"),
            Var("balance_last_due_date", "amount"),
            Var("balance_previous_due_date", "amount"),
            Var("new_transaction_last_cycle", "bool"),
            Var("new_transaction_previous_cycle", "bool"),
        ),
        outputs=("fees_imposed",),
        readings={
            "the three-cycle limit applies when the balance was not below the "
            "limit by the due date of both of the last two cycles, so a "
            "reduction by one of them lifts it": _over_at_both,
            "the three-cycle limit applies when the balance was not below the "
            "limit by the due date of at least one of the last two cycles": (
                _over_at_either
            ),
        },
        probes=_probes,
        valid=_valid,
        source="primary",
    )
]
