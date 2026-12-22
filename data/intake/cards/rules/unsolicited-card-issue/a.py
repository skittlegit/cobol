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
# Paragraph 5(22): a renewal or replacement is never an unsolicited card, and
# a new account after closure is not a replacement.
CAN_BE_UNSOLICITED = ("first_card", "new_account_after_closure")
# Paragraph 5(22): "a specific written / digital request or an application".
DEFINED_REQUESTS = ("written_request", "digital_request", "application")


def _reading(requests_for_upgradation):
    def read(x):
        if x["issue_type"] == "upgradation":
            prohibited = x["request_form"] not in requests_for_upgradation
        else:
            prohibited = (
                x["issue_type"] in CAN_BE_UNSOLICITED
                and x["request_form"] not in DEFINED_REQUESTS
            )
        return {"carried_out": exactly(False)} if prohibited else {}

    return read


def _probes():
    return [
        {"issue_type": issue_type, "request_form": request_form}
        for issue_type, request_form in product(ISSUE_TYPES, REQUEST_FORMS)
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="unsolicited-card-issue",
        record="11#8",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 11(4), with paragraph 5(22) and (23)"
        ),
        effective="2025-11-28",
        inputs=(
            Var("issue_type", "enum", ISSUE_TYPES),
            Var("request_form", "enum", REQUEST_FORMS),
        ),
        outputs=("carried_out",),
        readings={
            "an upgradation is unsolicited without a written or digital request or an application": _reading(
                DEFINED_REQUESTS
            ),
            "an upgradation is unsolicited only if not asked for in any form, even orally": _reading(
                DEFINED_REQUESTS + ("oral_request",)
            ),
        },
        probes=_probes,
        source="primary",
        notes=(
            "Paragraph 5(22) defines 'unsolicited' for the issue of a card only; "
            "the readings differ on carrying that definition over to upgradation. "
            "Declining to issue or upgrade is never a breach of this clause."
        ),
    )
]
