from rulekit import Rule, Var, exactly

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

# Paragraph 5(22): renewal and replacement are never unsolicited; a new account
# after closure is not a replacement.
NEW_CARDS = ("first_card", "new_account_after_closure")
SOLICITING_FORMS = ("written_request", "digital_request", "application")


def upgradation_needs_the_same_request_as_a_card(x):
    if x["issue_type"] in NEW_CARDS or x["issue_type"] == "upgradation":
        if x["request_form"] not in SOLICITING_FORMS:
            return {"carried_out": exactly(False)}
    return {}


def upgradation_is_solicited_by_any_request(x):
    if x["issue_type"] in NEW_CARDS and x["request_form"] not in SOLICITING_FORMS:
        return {"carried_out": exactly(False)}
    if x["issue_type"] == "upgradation" and x["request_form"] == "none":
        return {"carried_out": exactly(False)}
    return {}


def probes():
    return [
        {"issue_type": issue_type, "request_form": request_form}
        for issue_type, request_form in product(ISSUE_TYPES, REQUEST_FORMS)
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="unsolicited-card-issue",
        record="11#8",
        cite=(
            "Paragraph 11(4), read with paragraph 5(22) and 5(23), RBI (Commercial "
            "Banks - Credit Cards and Debit Cards: Issuance and Conduct) Directions, 2025"
        ),
        effective="2025-11-28",
        inputs=(
            Var("issue_type", "enum", ISSUE_TYPES),
            Var("request_form", "enum", REQUEST_FORMS),
        ),
        outputs=("carried_out",),
        readings={
            "an upgradation is unsolicited without a written or digital request "
            "or an application, as a card is": (
                upgradation_needs_the_same_request_as_a_card
            ),
            "an upgradation is unsolicited only if the customer did not ask for it "
            "in any form": upgradation_is_solicited_by_any_request,
        },
        probes=probes,
        source="primary",
        notes=(
            "The definition in paragraph 5(22) speaks only of cards, hence two "
            "readings for an orally requested upgradation. The text never obliges "
            "the card-issuer to issue, so a refusal is always allowed."
        ),
    )
]
