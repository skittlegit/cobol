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

# Paragraph 5(22): what renewal and replacement include. A new account after
# closure is not a replacement.
RENEWED_OR_REPLACED = (
    "renewal_on_expiry",
    "replacement_account_relationship_change",
    "replacement_new_technology",
    "replacement_lost_blocked_or_suspended",
)

ZERO = Decimal("0")

# The most working days after the day confirmation was sought.
COUNTING = {
    "the seven working days start after the day confirmation was sought": 7,
    "the day confirmation was sought is the first of the seven working days": 6,
}

# What "subject to payment of all dues" does while dues are unpaid.
DUES = {
    "unpaid dues release the card-issuer from closing": False,
    "unpaid dues forbid the closure": True,
}

# Paragraph 11(4) has the duty to intimate, in an explanation on unsolicited
# cards; paragraph 11(6) does not repeat it.
INTIMATION = {
    "every closure for want of consent is intimated": ISSUE_TYPES,
    "only closure of a card of a kind that can be unsolicited is intimated": (
        "first_card",
        "new_account_after_closure",
    ),
}


def make_reading(most_days, dues_forbid_closure, intimated_types):
    def reading(x):
        if x["consent_received"]:
            return {}
        required = {"closure_cost": at_most(ZERO)}
        if x["issue_type"] in RENEWED_OR_REPLACED and x["dues_unpaid"] > 0:
            if dues_forbid_closure:
                required["account_closed"] = exactly(False)
            return required
        required["account_closed"] = exactly(True)
        required["working_days_to_close"] = at_most(most_days)
        if x["issue_type"] in intimated_types:
            required["customer_intimated"] = exactly(True)
        return required

    return reading


READINGS = {
    f"{counting}; {dues}; {intimation}": make_reading(days, forbid, types)
    for (counting, days), (dues, forbid), (intimation, types) in product(
        COUNTING.items(), DUES.items(), INTIMATION.items()
    )
}


def probes():
    return [
        {
            "consent_received": consent,
            "issue_type": issue_type,
            "dues_unpaid": Decimal(dues),
        }
        for consent, issue_type, dues in product(
            (False, True), ISSUE_TYPES, ("0", "0.01", "1500.00")
        )
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="inactivated-card-closure",
        record="11#12",
        cite=(
            "Paragraph 11(4), Explanation, and paragraph 11(6), read with paragraph "
            "5(22), RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance "
            "and Conduct) Directions, 2025"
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
        readings=READINGS,
        probes=probes,
        valid=lambda x: x["dues_unpaid"] >= 0,
        source="primary",
        notes=(
            "The interface does not say whether a first card or a new account was "
            "in fact unsolicited, so the narrower reading on intimation applies to "
            "both kinds. Dues hold up the closure only of a renewed or replaced card."
        ),
    )
]
