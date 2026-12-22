from rulekit import Rule, Var, at_least

from decimal import Decimal
from itertools import product

ISSUE_TYPES = (
    "first_card",
    "renewal_on_expiry",
    "replacement_account_relationship_change",
    "replacement_new_technology",
    "replacement_lost_blocked_or_suspended",
    "new_account_after_closure",
    "upgradation",
)
REQUEST_FORMS = (
    "written_request",
    "digital_request",
    "oral_request",
    "application",
    "none",
)
CONSENTS = ("explicit", "implied", "none")

# Paragraph 5(22): renewal and replacement are never unsolicited; a new account
# after closure is not a replacement.
NEW_CARDS = ("first_card", "new_account_after_closure")
UNSOLICITING_FORMS = ("oral_request", "none")

# Which upgradations the sentence covers: the request forms it applies to.
UPGRADES = {
    "any upgradation without explicit consent is covered": REQUEST_FORMS,
    "an upgradation is covered only without a written or digital request or an "
    "application": UNSOLICITING_FORMS,
    "an upgradation is covered only if it was not asked for in any form": ("none",),
}

# Whether "and activated" also qualifies "an unsolicited card is issued".
ACTIVATION = {
    "an unsolicited card must also have been activated": True,
    "activation matters only for an upgraded card": False,
}


def make_reading(card_needs_activation, upgrade_forms):
    def reading(x):
        if x["consent"] == "explicit" or x["charges_billed"] <= 0:
            return {}
        if x["issue_type"] in NEW_CARDS:
            covered = x["request_form"] in UNSOLICITING_FORMS and (
                x["activated"] or not card_needs_activation
            )
        elif x["issue_type"] == "upgradation":
            covered = x["request_form"] in upgrade_forms and x["activated"]
        else:
            covered = False
        if not covered:
            return {}
        return {
            "charges_reversed": at_least(x["charges_billed"]),
            "penalty": at_least(2 * x["charges_billed"]),
        }

    return reading


READINGS = {
    f"{activation}; {upgrade}": make_reading(needed, forms)
    for (activation, needed), (upgrade, forms) in product(
        ACTIVATION.items(), UPGRADES.items()
    )
}


def probes():
    cases = [
        {
            "issue_type": issue_type,
            "request_form": request_form,
            "activated": activated,
            "consent": consent,
            "charges_billed": Decimal("500.00"),
        }
        for issue_type, request_form, activated, consent in product(
            ISSUE_TYPES, REQUEST_FORMS, (True, False), CONSENTS
        )
    ]
    cases += [
        {
            "issue_type": issue_type,
            "request_form": "none",
            "activated": True,
            "consent": "none",
            "charges_billed": Decimal(billed),
        }
        for issue_type, billed in product(
            ("first_card", "new_account_after_closure", "upgradation"),
            ("0", "0.01", "499.99", "1234.56"),
        )
    ]
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="unsolicited-card-penalty",
        record="11#9",
        cite=(
            "Paragraph 11(4), read with paragraph 5(22) and 5(23), RBI (Commercial "
            "Banks - Credit Cards and Debit Cards: Issuance and Conduct) Directions, 2025"
        ),
        effective="2025-11-28",
        inputs=(
            Var("issue_type", "enum", ISSUE_TYPES),
            Var("request_form", "enum", REQUEST_FORMS),
            Var("activated", "bool"),
            Var("consent", "enum", CONSENTS),
            Var("charges_billed", "amount"),
        ),
        outputs=("charges_reversed", "penalty"),
        readings=READINGS,
        probes=probes,
        valid=lambda x: x["charges_billed"] >= 0,
        source="primary",
        notes=(
            "Implied consent is not explicit consent. The penalty is on top of the "
            "reversal. All the charges billed must be reversed, so the penalty is "
            "twice the charges billed; paying more is allowed."
        ),
    )
]
