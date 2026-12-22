from rulekit import Allowed, Reading, Rule, Var, at_most

from decimal import Decimal
from itertools import product
from typing import Any

CAUSES = (
    "transaction_alone",
    "transaction_and_other_causes",
    "unreplenished_credit_alone",
    "plan_charges_this_cycle_alone",
    "plan_charges_earlier_cycle_alone",
    "non_plan_charges_alone",
)
TRANSACTION_CAUSES = ("transaction_alone", "transaction_and_other_causes")
# (j)(2) and (j)(4). Charges from an earlier cycle, and charges that are not
# part of the plan, are outside (j)(4).
BARRED_CAUSES = ("unreplenished_credit_alone", "plan_charges_this_cycle_alone")
MAX_CYCLES = 3


def _reading(one_reduction_lifts_cap: bool, cap_needs_transaction_cause: bool) -> Reading:
    def capped(x: dict[str, Any]) -> bool:
        """Whether (j)(1)(i), second sentence, bars a fee this cycle."""
        if x["earlier_fee_cycles"] + 1 <= MAX_CYCLES:
            return False
        if x["new_transaction_last_cycle"] or x["new_transaction_previous_cycle"]:
            return False  # (j)(1)(ii)
        if cap_needs_transaction_cause and x["over_limit_cause"] not in TRANSACTION_CAUSES:
            return False
        reduced = (
            x["balance_last_due_date"] < x["credit_limit"],
            x["balance_previous_due_date"] < x["credit_limit"],
        )
        return not (any(reduced) if one_reduction_lifts_cap else all(reduced))

    def reading(x: dict[str, Any]) -> dict[str, Allowed]:
        barred = (
            not x["limit_exceeded"]
            or x["over_limit_cause"] in BARRED_CAUSES
            or capped(x)
        )
        return {"fees_imposed": at_most(0 if barred else 1)}

    return reading


def _probes() -> list[dict[str, Any]]:
    limit = Decimal("1000.00")
    below, at, above = Decimal("999.99"), limit, Decimal("1000.01")

    def case(**changes: Any) -> dict[str, Any]:
        x: dict[str, Any] = {
            "limit_exceeded": True,
            "over_limit_cause": "transaction_alone",
            "earlier_fee_cycles": 0,
            "credit_limit": limit,
            "balance_last_due_date": above,
            "balance_previous_due_date": above,
            "new_transaction_last_cycle": False,
            "new_transaction_previous_cycle": False,
        }
        x.update(changes)
        return x

    probes = [
        case(limit_exceeded=exceeded, over_limit_cause=cause, earlier_fee_cycles=earlier)
        for exceeded, cause, earlier in product((True, False), CAUSES, (0, 1, 2, 3, 4))
    ]
    probes += [
        case(
            earlier_fee_cycles=earlier,
            balance_last_due_date=last,
            balance_previous_due_date=previous,
            new_transaction_last_cycle=new_last,
            new_transaction_previous_cycle=new_previous,
        )
        for earlier, last, previous, new_last, new_previous in product(
            (2, 3), (below, at, above), (below, at, above), (False, True), (False, True)
        )
    ]
    return probes


VERSIONS: list[Rule] = [
    Rule(
        id="over-limit-fee-2",
        record="1026.56(j)(1)(i)#1",
        cite="12 CFR 1026.56(j)(1)(i), (j)(1)(ii), (j)(2) and (j)(4)",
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
            "cap applies if the balance was below the limit by neither due date; "
            "whatever now keeps the account over": _reading(True, False),
            "cap applies if the balance was below the limit by neither due date; "
            "only where a transaction put the account over": _reading(True, True),
            "cap applies if the balance was not below the limit by one of the due dates; "
            "whatever now keeps the account over": _reading(False, False),
            "cap applies if the balance was not below the limit by one of the due dates; "
            "only where a transaction put the account over": _reading(False, True),
        },
        probes=_probes,
        valid=lambda x: x["earlier_fee_cycles"] >= 0 and x["credit_limit"] >= 0,
        source="primary",
    )
]
