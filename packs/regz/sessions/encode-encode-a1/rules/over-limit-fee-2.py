from rulekit import Rule, Var, at_most

from decimal import Decimal
from itertools import product

CAUSES = (
    "transaction_alone",
    "transaction_and_other_causes",
    "unreplenished_credit_alone",
    "plan_charges_this_cycle_alone",
    "plan_charges_earlier_cycle_alone",
    "non_plan_charges_alone",
)
# (j)(2) and (j)(4). Charges from an earlier cycle, and charges that are not part
# of the plan, are outside (j)(4).
BARRED_CAUSES = ("unreplenished_credit_alone", "plan_charges_this_cycle_alone")
CHARGES_ALONE = (
    "plan_charges_this_cycle_alone",
    "plan_charges_earlier_cycle_alone",
    "non_plan_charges_alone",
)


def fee_barred(x, not_reduced):
    """Whether no fee at all may be imposed for this cycle. `not_reduced` says,
    from whether the balance was below the limit by each of the last two due
    dates, whether the condition of the three-cycle limit is met."""
    if not x["limit_exceeded"]:
        return True
    if x["over_limit_cause"] in BARRED_CAUSES:
        return True
    below_last = x["balance_last_due_date"] < x["credit_limit"]
    below_previous = x["balance_previous_due_date"] < x["credit_limit"]
    # Comment 56(j)-2.ii: from the second cycle on, no fee for the same
    # transaction in a cycle by whose due date the balance was below the limit.
    if (
        x["earlier_fee_cycles"] >= 1
        and below_last
        and not x["new_transaction_last_cycle"]
    ):
        return True
    # (j)(1)(i), second sentence, and the exception in (j)(1)(ii).
    return (
        x["earlier_fee_cycles"] >= 3
        and not_reduced(below_last, below_previous)
        and not x["new_transaction_last_cycle"]
        and not x["new_transaction_previous_cycle"]
    )


def reduced_in_neither(x):
    barred = fee_barred(x, lambda last, previous: not last and not previous)
    return {"fees_imposed": at_most(0 if barred else 1)}


def not_reduced_in_one_or_both(x):
    barred = fee_barred(x, lambda last, previous: not last or not previous)
    return {"fees_imposed": at_most(0 if barred else 1)}


def valid(x):
    if x["earlier_fee_cycles"] < 0 or x["credit_limit"] < 0:
        return False
    if x["new_transaction_last_cycle"]:
        # An over-the-limit transaction in this cycle takes the balance over the
        # limit in this cycle, so charges alone cannot be what did.
        if not x["limit_exceeded"] or x["over_limit_cause"] in CHARGES_ALONE:
            return False
    return True


def case(**changes):
    x = {
        "limit_exceeded": True,
        "over_limit_cause": "transaction_alone",
        "earlier_fee_cycles": 0,
        "credit_limit": Decimal("1000.00"),
        "balance_last_due_date": Decimal("1200.00"),
        "balance_previous_due_date": Decimal("1200.00"),
        "new_transaction_last_cycle": False,
        "new_transaction_previous_cycle": False,
    }
    x.update(changes)
    return x


def probes():
    out = []
    for cause, earlier in product(CAUSES, (0, 1, 2, 3)):
        for exceeded in (True, False):
            out.append(
                case(
                    limit_exceeded=exceeded,
                    over_limit_cause=cause,
                    earlier_fee_cycles=earlier,
                )
            )
    around_limit = (Decimal("999.99"), Decimal("1000.00"), Decimal("1000.01"))
    for earlier, last, previous, new_last, new_previous in product(
        (0, 1, 2, 3, 4), around_limit, around_limit, (False, True), (False, True)
    ):
        out.append(
            case(
                earlier_fee_cycles=earlier,
                balance_last_due_date=last,
                balance_previous_due_date=previous,
                new_transaction_last_cycle=new_last,
                new_transaction_previous_cycle=new_previous,
            )
        )
    return out


VERSIONS: list[Rule] = [
    Rule(
        id="over-limit-fee-2",
        record="1026.56(j)(1)(i)#1",
        cite="12 CFR 1026.56(j)(1), (j)(2) and (j)(4)",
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
            "three-cycle limit applies if the balance was reduced by neither due date": reduced_in_neither,
            "three-cycle limit applies if the balance was not reduced by one or both due dates": not_reduced_in_one_or_both,
        },
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "With no earlier fee for the transaction, the inputs do not show whether "
            "this is its second or a later cycle, so comment 56(j)-2.ii is applied "
            "only from one earlier fee cycle on."
        ),
    )
]
