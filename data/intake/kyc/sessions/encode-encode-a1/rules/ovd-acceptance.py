from rulekit import Rule, Var, exactly

LISTED = (
    "passport",
    "driving_licence",
    "aadhaar_possession_proof",
    "voter_identity_card",
    "nrega_job_card",
    "national_population_register_letter",
)
NAME_CHANGE_PROOF = ("state_marriage_certificate", "gazette_notification")


def _reading(uidai_form_required):
    def reading(x):
        document = x["document_type"]
        is_ovd = document in LISTED
        if document == "nrega_job_card" and not x["signed_by_state_officer"]:
            is_ovd = False
        if (
            document == "national_population_register_letter"
            and not x["has_name_and_address"]
        ):
            is_ovd = False
        if (
            uidai_form_required
            and document == "aadhaar_possession_proof"
            and not x["in_uidai_issued_form"]
        ):
            is_ovd = False
        if (
            x["name_changed_since_issue"]
            and x["name_change_support"] not in NAME_CHANGE_PROOF
        ):
            is_ovd = False
        return {"accepted_as_ovd": exactly(is_ovd)}

    return reading


DOCUMENT_TYPES = (
    "passport",
    "pan_card",
    "driving_licence",
    "utility_bill",
    "aadhaar_possession_proof",
    "voter_identity_card",
    "property_or_municipal_tax_receipt",
    "nrega_job_card",
    "pension_payment_order",
    "national_population_register_letter",
    "employer_accommodation_letter",
    "marriage_certificate",
    "other",
)
SUPPORTS = (
    "none",
    "state_marriage_certificate",
    "customer_declaration",
    "gazette_notification",
    "other",
)


def _case(document, **changes):
    case = {
        "document_type": document,
        "signed_by_state_officer": document == "nrega_job_card",
        "has_name_and_address": True,
        "in_uidai_issued_form": document == "aadhaar_possession_proof",
        "name_changed_since_issue": False,
        "name_change_support": "none",
    }
    case.update(changes)
    return case


def probes():
    cases = [_case(document) for document in DOCUMENT_TYPES]
    cases += [
        _case("nrega_job_card", signed_by_state_officer=False),
        _case("national_population_register_letter", has_name_and_address=False),
        _case("passport", has_name_and_address=False),
        _case("aadhaar_possession_proof", in_uidai_issued_form=False),
    ]
    for support in SUPPORTS:
        for document in ("passport", "voter_identity_card", "pan_card"):
            cases.append(
                _case(
                    document,
                    name_changed_since_issue=True,
                    name_change_support=support,
                )
            )
    cases.append(
        _case(
            "nrega_job_card",
            signed_by_state_officer=False,
            name_changed_since_issue=True,
            name_change_support="gazette_notification",
        )
    )
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="ovd-acceptance",
        record="5#22",
        cite="RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
        "paragraph 5(1)(xiv)",
        effective="2025-11-28",
        inputs=(
            Var("document_type", "enum", DOCUMENT_TYPES),
            Var("signed_by_state_officer", "bool"),
            Var("has_name_and_address", "bool"),
            Var("in_uidai_issued_form", "bool"),
            Var("name_changed_since_issue", "bool"),
            Var("name_change_support", "enum", SUPPORTS),
        ),
        outputs=("accepted_as_ovd",),
        readings={
            "proof of possession of Aadhaar is an OVD only in a form UIDAI issues": (
                _reading(uidai_form_required=True)
            ),
            "the UIDAI form is an option; any proof of possession of Aadhaar is an OVD": (
                _reading(uidai_form_required=False)
            ),
        },
        probes=probes,
        source="primary",
        notes="'Containing details of name and address' qualifies only the National "
        "Population Register letter: provisos (b) and (d) contemplate other OVDs "
        "without a (current) address. Documents deemed OVDs for proof of address "
        "only are not OVDs in general.",
    )
]
