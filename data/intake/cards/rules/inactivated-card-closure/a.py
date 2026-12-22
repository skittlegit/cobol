from rulekit import Rule, Var, at_most, exactly

from decimal import Decimal
from itertools import product

ISSUE_TYPES = (
    "first_card",
    "renewal_on_expiry",
    "replacement_account_relationship_change",
    "replacement_new_technology",
    "replacement_lost_blocked_or_suspended",
    "new_account_after_closure",
)
# Paragraph 5(22): what renewal and replacement cover. A new account after a
# previous one was closed is neither.
RENEWED_OR_REPLACED = (
    "renewal_on_expiry",
    "replacement_account_relationship_change",
    "replacement_new_technology",
    "replacement_lost_blocked_or_suspended",
)
WORKING_DAYS = 7
ZERO = Decimal("0")


def _reading(dues_bar_closure, intimation_for_every_card):
    def read(x):
        if x["consent_received"]:
            return {}
        renewed_or_replaced = x["issue_type"] in RENEWED_OR_REPLACED
        required = {"closure_cost": at_most(ZERO)}
        if renewed_or_replaced and x["dues_unpaid"] > 0:
            if dues_bar_closure:
                required["account_closed"] = exactly(False)
            return required
        required["account_closed"] = exactly(True)
        required["working_days_to_close"] = at_most(WORKING_DAYS)
        if intimation_for_every_card or not renewed_or_replaced:
            required["customer_intimated"] = exactly(True)
        return required

    return read


def _probes():
    return [
        {
            "consent_received": consent,
            "issue_type": issue_type,
            "dues_unpaid": Decimal(dues),
        }
        for consent, issue_type, dues in product(
            (False, True), ISSUE_TYPES, ("0", "0.01", "2500.00")
        )
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="inactivated-card-closure",
        record="11#12",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 11(4) Explanation and paragraph "
            "11(6), with paragraph 5(22)"
        ),
        effective="2025-11-28",
        inputs=(
            Var("consent_received", "bool"),
            Var("issue_type", "enum", ISSUE_TYPES),
            Var("dues_unpaid", "amount"),
        ),
        outputs=(
            "account_closed",
            "working_days_to_close",
            "closure_cost",
            "customer_intimated",
        ),
        readings={
            "unpaid dues on a renewed or replaced card excuse closure; every closure is intimated": _reading(
                False, True
            ),
            "unpaid dues on a renewed or replaced card excuse closure; renewed and replaced cards need no intimation": _reading(
                False, False
            ),
            "unpaid dues on a renewed or replaced card forbid closure; every closure is intimated": _reading(
                True, True
            ),
            "unpaid dues on a renewed or replaced card forbid closure; renewed and replaced cards need no intimation": _reading(
                True, False
            ),
        },
        probes=_probes,
        valid=lambda x: x["dues_unpaid"] >= 0,
        source="primary",
        notes=(
            "The duty to intimate is stated in paragraph 11(4), on unsolicited "
            "cards, and not repeated in 11(6). A renewed or replaced card is never "
            "unsolicited, hence the readings on intimation. The interface does not "
            "say whether a first card or new account was unsolicited; the duty is "
            "applied to all of them."
        ),
    )
]
