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
TRANSACTION_CAUSES = CAUSES[:2]
# (j)(2) and (j)(4)
BARRED_CAUSES = ("unreplenished_credit_alone", "plan_charges_this_cycle_alone")


def _reading(one_unreduced_cycle_is_enough, cap_needs_transaction_cause):
    def reading(x):
        none, one = {"fees_imposed": at_most(0)}, {"fees_imposed": at_most(1)}

        if not x["limit_exceeded"] or x["over_limit_cause"] in BARRED_CAUSES:
            return none

        # The three-cycle cap, (j)(1)(i), and its exception, (j)(1)(ii).
        if cap_needs_transaction_cause:
            if x["over_limit_cause"] not in TRANSACTION_CAUSES:
                return one
        if x["new_transaction_last_cycle"] or x["new_transaction_previous_cycle"]:
            return one
        # A balance equal to the limit has not been reduced below it.
        unreduced = (
            x["balance_last_due_date"] >= x["credit_limit"],
            x["balance_previous_due_date"] >= x["credit_limit"],
        )
        capped = any(unreduced) if one_unreduced_cycle_is_enough else all(unreduced)
        # With three earlier cycles, a fee now would make a fourth.
        if capped and x["earlier_fee_cycles"] >= 3:
            return none
        return one

    return reading


def _probes():
    limit = Decimal("1000.00")
    below, at, above = Decimal("999.99"), limit, Decimal("1000.01")
    base = {
        "limit_exceeded": True,
        "over_limit_cause": "transaction_alone",
        "earlier_fee_cycles": 0,
        "credit_limit": limit,
        "balance_last_due_date": above,
        "balance_previous_due_date": above,
        "new_transaction_last_cycle": False,
        "new_transaction_previous_cycle": False,
    }
    probes = []
    # Each cause, over the limit or not, on both sides of the cap.
    for exceeded, cause, earlier in product((True, False), CAUSES, (0, 2, 3)):
        probes.append(
            {
                **base,
                "limit_exceeded": exceeded,
                "over_limit_cause": cause,
                "earlier_fee_cycles": earlier,
            }
        )
    # The number of earlier cycles against the balances at the two due dates.
    for earlier, last, previous in product(
        (1, 2, 3, 4), (below, at, above), (below, at, above)
    ):
        probes.append(
            {
                **base,
                "earlier_fee_cycles": earlier,
                "balance_last_due_date": last,
                "balance_previous_due_date": previous,
            }
        )
    # Another over-the-limit transaction in one, the other, or both cycles.
    for earlier, new_last, new_previous in product(
        (2, 3, 4), (True, False), (True, False)
    ):
        probes.append(
            {
                **base,
                "earlier_fee_cycles": earlier,
                "new_transaction_last_cycle": new_last,
                "new_transaction_previous_cycle": new_previous,
            }
        )
    return probes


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
            "the cap applies if the balance was not brought below the limit in "
            "either cycle; it applies whatever put the account over": _reading(
                False, False
            ),
            "the cap applies if the balance was not brought below the limit in "
            "either cycle; it applies only while a transaction keeps the account "
            "over": _reading(False, True),
            "the cap applies if the balance was left at or over the limit in at "
            "least one of the cycles; it applies whatever put the account "
            "over": _reading(True, False),
            "the cap applies if the balance was left at or over the limit in at "
            "least one of the cycles; it applies only while a transaction keeps "
            "the account over": _reading(True, True),
        },
        probes=_probes,
        valid=lambda x: x["earlier_fee_cycles"] >= 0 and x["credit_limit"] >= 0,
        marks={"earlier_fee_cycles": (3,)},
        source="primary",
    )
]
