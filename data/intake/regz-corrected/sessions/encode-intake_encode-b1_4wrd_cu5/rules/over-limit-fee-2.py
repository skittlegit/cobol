from rulekit import Allowed, Reading, Rule, Var, at_most

from decimal import Decimal
from itertools import product
from typing import Any

TRANSACTION_CAUSES = ("transaction_alone", "transaction_and_other_causes")
# (j)(2) and (j)(4): over the limit solely for one of these, no fee.
BARRED_CAUSES = ("unreplenished_credit_alone", "plan_charges_this_cycle_alone")
OTHER_CAUSES = ("plan_charges_earlier_cycle_alone", "non_plan_charges_alone")
CAUSES = (
    "transaction_alone",
    "transaction_and_other_causes",
    "unreplenished_credit_alone",
    "plan_charges_this_cycle_alone",
    "plan_charges_earlier_cycle_alone",
    "non_plan_charges_alone",
)

INPUTS = (
    Var("limit_exceeded", "bool"),
    Var("over_limit_cause", "enum", CAUSES),
    Var("earlier_fee_cycles", "int"),
    Var("credit_limit", "amount"),
    Var("balance_last_due_date", "amount"),
    Var("balance_previous_due_date", "amount"),
    Var("new_transaction_last_cycle", "bool"),
    Var("new_transaction_previous_cycle", "bool"),
)


def _reading(one_date_is_enough: bool, only_last_cycle_survives: bool) -> Reading:
    """one_date_is_enough: the three-cycle limit applies if the balance was not
    below the credit limit at one of the two due dates; otherwise it applies
    only if the balance was not below it at both.

    only_last_cycle_survives: once the balance is below the limit at the most
    recent due date, only another transaction in the most recent cycle can
    carry a fee; otherwise one in either of the last two cycles can."""

    def fee_allowed(x: dict[str, Any]) -> bool:
        if not x["limit_exceeded"] or x["over_limit_cause"] in BARRED_CAUSES:
            return False
        if x["over_limit_cause"] not in TRANSACTION_CAUSES:
            return True  # no over-the-limit transaction to count cycles for
        earlier = x["earlier_fee_cycles"]
        new_last = x["new_transaction_last_cycle"]
        new_either = new_last or x["new_transaction_previous_cycle"]
        over_last = x["balance_last_due_date"] >= x["credit_limit"]
        over_previous = x["balance_previous_due_date"] >= x["credit_limit"]

        # The ruling: no other fee for the same transaction once below the limit.
        survives = new_last if only_last_cycle_survives else new_either
        if earlier >= 1 and not over_last and not survives:
            return False

        # (j)(1)(i): no fourth cycle, unless (j)(1)(ii) lifts the limit.
        if one_date_is_enough:
            not_reduced = over_last or over_previous
        else:
            not_reduced = over_last and over_previous
        return not (earlier >= 3 and not_reduced and not new_either)

    def reading(x: dict[str, Any]) -> dict[str, Allowed]:
        return {"fees_imposed": at_most(1 if fee_allowed(x) else 0)}

    return reading


def _valid(x: dict[str, Any]) -> bool:
    return x["earlier_fee_cycles"] >= 0 and x["credit_limit"] >= 0


def _case(**changes: Any) -> dict[str, Any]:
    x: dict[str, Any] = {
        "limit_exceeded": True,
        "over_limit_cause": "transaction_alone",
        "earlier_fee_cycles": 0,
        "credit_limit": Decimal("1000.00"),
        "balance_last_due_date": Decimal("1100.00"),
        "balance_previous_due_date": Decimal("1100.00"),
        "new_transaction_last_cycle": False,
        "new_transaction_previous_cycle": False,
    }
    x.update(changes)
    return x


def _probes() -> list[dict[str, Any]]:
    cases = [
        _case(limit_exceeded=exceeded, over_limit_cause=cause, earlier_fee_cycles=earlier)
        for exceeded, cause, earlier in product((True, False), CAUSES, (0, 2, 3))
        if earlier == 0 or cause in TRANSACTION_CAUSES
    ]
    # Each count of earlier cycles, with each balance just below, at and just
    # above the limit, and with and without another transaction in each cycle.
    around = (Decimal("999.99"), Decimal("1000.00"), Decimal("1000.01"))
    for earlier, last, previous, new_last, new_previous in product(
        (0, 1, 2, 3, 4), around, around, (False, True), (False, True)
    ):
        cases.append(
            _case(
                earlier_fee_cycles=earlier,
                balance_last_due_date=last,
                balance_previous_due_date=previous,
                new_transaction_last_cycle=new_last,
                new_transaction_previous_cycle=new_previous,
            )
        )
    # A balance below the limit when no transaction put the account over.
    for cause in OTHER_CAUSES + BARRED_CAUSES:
        cases.append(
            _case(over_limit_cause=cause, balance_last_due_date=Decimal("999.99"))
        )
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="over-limit-fee-2",
        record="1026.56(j)(1)(i)#1",
        cite="12 CFR 1026.56(j)(1)(i), (j)(1)(ii), (j)(2) and (j)(4)",
        effective="2026-12-18",
        inputs=INPUTS,
        outputs=("fees_imposed",),
        readings={
            "three-cycle limit applies if not below the limit at both due dates; "
            "once below, only a new transaction in the last cycle can carry a fee":
                _reading(False, True),
            "three-cycle limit applies if not below the limit at both due dates; "
            "once below, a new transaction in either of the last two cycles can carry a fee":
                _reading(False, False),
            "three-cycle limit applies if not below the limit at one of the due dates; "
            "once below, only a new transaction in the last cycle can carry a fee":
                _reading(True, True),
            "three-cycle limit applies if not below the limit at one of the due dates; "
            "once below, a new transaction in either of the last two cycles can carry a fee":
                _reading(True, False),
        },
        probes=_probes,
        valid=_valid,
        marks={"earlier_fee_cycles": (3,)},
        source="primary",
        notes=(
            "The three-cycle limit and the ruling on a balance brought below the "
            "limit concern the same over-the-limit transaction, so they are applied "
            "only where a transaction helped put the account over the limit. The "
            "ruling bars another fee, so it is applied only after at least one."
        ),
    )
]
