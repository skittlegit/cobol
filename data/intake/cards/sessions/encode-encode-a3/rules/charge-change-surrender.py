"""Surrender of a card because of a change in charges."""

from decimal import Decimal

from rulekit import Rule, Var, at_most, exactly


def _covered(x):
    return x["due_to_charge_change"] and x["change_disadvantageous"]


def _dues_condition_everything(x):
    if _covered(x) and x["outstanding_dues"] <= 0:
        return {
            "surrender_accepted": exactly(True),
            "closure_charge": at_most(Decimal("0")),
        }
    return {}


def _dues_condition_surrender_only(x):
    if not _covered(x):
        return {}
    required = {"closure_charge": at_most(Decimal("0"))}
    if x["outstanding_dues"] <= 0:
        required["surrender_accepted"] = exactly(True)
    return required


def _probes():
    return [
        {
            "due_to_charge_change": due_to_change,
            "change_disadvantageous": disadvantageous,
            "outstanding_dues": Decimal(dues),
        }
        for due_to_change in (True, False)
        for disadvantageous in (True, False)
        for dues in ("0", "0.01", "5000")
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="charge-change-surrender",
        record="23#21",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 23(7)"
        ),
        effective="2025-11-28",
        inputs=(
            Var("due_to_charge_change", "bool"),
            Var("change_disadvantageous", "bool"),
            Var("outstanding_dues", "amount"),
        ),
        outputs=("surrender_accepted", "closure_charge"),
        readings={
            "payment of all dues is a condition of both the surrender and the "
            "freedom from charge": _dues_condition_everything,
            "payment of all dues is a condition of the surrender only; a closure "
            "charge is never allowed": _dues_condition_surrender_only,
        },
        probes=_probes,
        valid=lambda x: x["outstanding_dues"] >= 0,
        source="primary",
        notes=(
            "Letting the cardholder surrender with dues unpaid is kinder than the "
            "text demands, so it is allowed. Other closure requests fall under "
            "paragraph 19, which is not encoded here."
        ),
    )
]
