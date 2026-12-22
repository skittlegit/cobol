from rulekit import ANYTHING, Rule, Var, at_most, exactly

from decimal import Decimal

ZERO = Decimal("0")


def _covered(x):
    return x["due_to_charge_change"] and x["change_disadvantageous"]


def _dues_condition_whole_right(x):
    if _covered(x) and x["outstanding_dues"] <= 0:
        return {"surrender_accepted": exactly(True), "closure_charge": at_most(ZERO)}
    return {"surrender_accepted": ANYTHING, "closure_charge": ANYTHING}


def _dues_condition_acceptance_only(x):
    if not _covered(x):
        return {"surrender_accepted": ANYTHING, "closure_charge": ANYTHING}
    accepted = exactly(True) if x["outstanding_dues"] <= 0 else ANYTHING
    return {"surrender_accepted": accepted, "closure_charge": at_most(ZERO)}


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
            "unpaid dues suspend both the right to surrender and the bar on a "
            "closure charge": _dues_condition_whole_right,
            "unpaid dues suspend only the right to surrender, a closure charge "
            "stays barred": _dues_condition_acceptance_only,
        },
        probes=_probes,
        notes=(
            "Closure requests for other reasons fall under paragraph 19, which is "
            "context here and not encoded."
        ),
    )
]
