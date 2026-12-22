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
# (j)(2) and (j)(4). Charges from an earlier cycle, or outside the plan, are
# not covered by (j)(4).
BARRED_CAUSES = ("unreplenished_credit_alone", "plan_charges_this_cycle_alone")


def _reading(cap_needs_both, cure_lasts, new_lifts_cure, transactions_only):
    def read(x):
        none = {"fees_imposed": at_most(0)}
        one = {"fees_imposed": at_most(1)}
        if not x["limit_exceeded"] or x["over_limit_cause"] in BARRED_CAUSES:
            return none
        if transactions_only and x["over_limit_cause"] not in TRANSACTION_CAUSES:
            return one

        below_last = x["balance_last_due_date"] < x["credit_limit"]
        below_previous = x["balance_previous_due_date"] < x["credit_limit"]
        new_transaction = (
            x["new_transaction_last_cycle"] or x["new_transaction_previous_cycle"]
        )

        # Ruling: no further fee for a transaction once the balance is below.
        cured = below_last or (cure_lasts and below_previous)
        if (
            x["earlier_fee_cycles"] >= 1
            and cured
            and not (new_lifts_cure and new_transaction)
        ):
            return none

        # (j)(1)(i), three cycles at most, with the exception in (j)(1)(ii).
        if cap_needs_both:
            not_reduced = not below_last and not below_previous
        else:
            not_reduced = not below_last or not below_previous
        if x["earlier_fee_cycles"] >= 3 and not_reduced and not new_transaction:
            return none
        return one

    return read


def _readings():
    cap = (
        (True, "three-cycle cap needs the balance not reduced by both due dates"),
        (False, "three-cycle cap needs the balance not reduced by one due date"),
    )
    cure = (
        (False, "only the latest due date can end the fees"),
        (True, "being below the limit at the earlier due date also ends the fees"),
    )
    new = (
        (True, "another transaction allows fees again after a reduction"),
        (False, "another transaction lifts only the three-cycle cap"),
    )
    scope = (
        (True, "cap and reduction cover only an excess a transaction caused"),
        (False, "cap and reduction cover an excess from any cause"),
    )
    return {
        "; ".join(name for _, name in choice): _reading(*(flag for flag, _ in choice))
        for choice in product(cap, cure, new, scope)
    }


def _valid(x):
    return x["earlier_fee_cycles"] >= 0 and x["credit_limit"] >= 0


def _case(**changes):
    x = {
        "limit_exceeded": True,
        "over_limit_cause": "transaction_alone",
        "earlier_fee_cycles": 0,
        "credit_limit": Decimal("1000.00"),
        "balance_last_due_date": Decimal("1100.00"),
        "balance_previous_due_date": Decimal("1100.00"),
        "new_transaction_last_cycle": False,
        "new_transaction_previous_cycle": False,
    }
    for name, value in changes.items():
        if name not in x:
            raise KeyError(name)
        x[name] = value
    return x


def _probes():
    cases = []
    # Every cause, over the limit or not, on both sides of the three-cycle cap.
    for exceeded, cause, earlier in product((True, False), CAUSES, (0, 1, 2, 3, 4)):
        cases.append(
            _case(
                limit_exceeded=exceeded,
                over_limit_cause=cause,
                earlier_fee_cycles=earlier,
            )
        )
    # Balances around the limit at each due date, with and without another
    # over-the-limit transaction in each of the two cycles.
    around = (Decimal("999.99"), Decimal("1000.00"), Decimal("1000.01"))
    flags = (False, True)
    for earlier, last, previous, new_last, new_previous in product(
        (0, 1, 2, 3, 4), around, around, flags, flags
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
    return cases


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
        readings=_readings(),
        probes=_probes,
        valid=_valid,
        marks={"earlier_fee_cycles": (3,)},
        notes="Imposing no fee is always allowed; the rule only sets a maximum.",
    )
]
