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
# Paragraph 5(22): renewals and replacements are never unsolicited cards.
CAN_BE_UNSOLICITED = ("first_card", "new_account_after_closure")
DEFINED_REQUESTS = ("written_request", "digital_request", "application")
ANY_REQUEST = DEFINED_REQUESTS + ("oral_request",)


def _reading(card_must_be_activated, requests_excusing_upgrade):
    """card_must_be_activated: whether "activated without the explicit consent"
    also qualifies an unsolicited card, or only an upgraded one.
    requests_excusing_upgrade: forms of request that take an upgradation out
    of the clause even without explicit consent."""

    def read(x):
        billed = x["charges_billed"]
        if billed <= 0:
            return {}
        activated_without_consent = x["activated"] and x["consent"] != "explicit"
        if x["issue_type"] == "upgradation":
            owed = (
                activated_without_consent
                and x["request_form"] not in requests_excusing_upgrade
            )
        else:
            unsolicited = (
                x["issue_type"] in CAN_BE_UNSOLICITED
                and x["request_form"] not in DEFINED_REQUESTS
            )
            owed = unsolicited and (
                activated_without_consent or not card_must_be_activated
            )
        if not owed:
            return {}
        return {
            "charges_reversed": at_least(billed),
            "penalty": at_least(2 * billed),
        }

    return read


def _case(issue_type, request_form, activated, consent, charges):
    return {
        "issue_type": issue_type,
        "request_form": request_form,
        "activated": activated,
        "consent": consent,
        "charges_billed": Decimal(charges),
    }


def _probes():
    cases = [
        _case(issue_type, request_form, True, "none", "500.00")
        for issue_type, request_form in product(ISSUE_TYPES, REQUEST_FORMS)
    ]
    cases += [
        _case(issue_type, "none", activated, consent, charges)
        for issue_type, activated, consent, charges in product(
            ("first_card", "new_account_after_closure", "upgradation"),
            (True, False),
            CONSENTS,
            ("0", "0.01", "999.99"),
        )
    ]
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="unsolicited-card-penalty",
        record="11#9",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 11(4), with paragraph 5(22) and (23)"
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
        readings={
            "card or upgrade must be activated without explicit consent; a request for the upgrade is no excuse": _reading(
                True, ()
            ),
            "card or upgrade must be activated without explicit consent; upgrade must lack a written or digital request or application": _reading(
                True, DEFINED_REQUESTS
            ),
            "card or upgrade must be activated without explicit consent; upgrade must not have been asked for in any form": _reading(
                True, ANY_REQUEST
            ),
            "activation without consent qualifies only the upgrade; a request for the upgrade is no excuse": _reading(
                False, ()
            ),
            "activation without consent qualifies only the upgrade; upgrade must lack a written or digital request or application": _reading(
                False, DEFINED_REQUESTS
            ),
            "activation without consent qualifies only the upgrade; upgrade must not have been asked for in any form": _reading(
                False, ANY_REQUEST
            ),
        },
        probes=_probes,
        valid=lambda x: x["charges_billed"] >= 0,
        source="primary",
        notes=(
            "All the charges billed must be reversed, so the penalty is at least "
            "twice the charges billed, on top of the reversal. Reversing or paying "
            "where the clause does not require it is kinder and allowed."
        ),
    )
]
