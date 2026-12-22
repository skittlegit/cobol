from rulekit import Rule, Var, exactly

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

LISTED = (
    "passport",
    "driving_licence",
    "aadhaar_possession_proof",
    "voter_identity_card",
    "nrega_job_card",
    "national_population_register_letter",
)
NAME_CHANGE_PROOF = ("state_marriage_certificate", "gazette_notification")


def make_reading(uidai_form_required):
    def read(x):
        document = x["document_type"]
        is_ovd = document in LISTED
        if document == "nrega_job_card":
            is_ovd = x["signed_by_state_officer"]
        elif document == "national_population_register_letter":
            is_ovd = x["has_name_and_address"]
        elif document == "aadhaar_possession_proof" and uidai_form_required:
            is_ovd = x["in_uidai_issued_form"]
        if x["name_changed_since_issue"]:
            is_ovd = is_ovd and x["name_change_support"] in NAME_CHANGE_PROOF
        return {"accepted_as_ovd": exactly(bool(is_ovd))}

    return read


def valid(x):
    # Support that shows a change of name presupposes a change of name.
    if not x["name_changed_since_issue"] and x["name_change_support"] != "none":
        return False
    # Only a proof of Aadhaar (or an unnamed document) can be in a UIDAI form.
    if x["in_uidai_issued_form"] and x["document_type"] not in (
        "aadhaar_possession_proof",
        "other",
    ):
        return False
    return True


def case(document_type, **changes):
    x = {
        "document_type": document_type,
        "signed_by_state_officer": document_type == "nrega_job_card",
        "has_name_and_address": True,
        "in_uidai_issued_form": document_type == "aadhaar_possession_proof",
        "name_changed_since_issue": False,
        "name_change_support": "none",
    }
    x.update(changes)
    return x


def probes():
    cases = [case(document) for document in DOCUMENT_TYPES]
    cases += [
        case("nrega_job_card", signed_by_state_officer=False),
        case("national_population_register_letter", has_name_and_address=False),
        case(
            "national_population_register_letter",
            has_name_and_address=False,
            signed_by_state_officer=True,
        ),
        case("aadhaar_possession_proof", in_uidai_issued_form=False),
        case("passport", has_name_and_address=False),
        case("driving_licence", signed_by_state_officer=True),
        case("pan_card", signed_by_state_officer=True),
        case("utility_bill", signed_by_state_officer=True),
    ]
    for document in LISTED + ("pan_card", "marriage_certificate"):
        for support in SUPPORTS:
            cases.append(
                case(
                    document,
                    name_changed_since_issue=True,
                    name_change_support=support,
                )
            )
    cases.append(
        case(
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
        cite=(
            "RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
            "paragraph 5(1)(xiv)"
        ),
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
            "aadhaar_proof_must_be_in_uidai_form": make_reading(True),
            "aadhaar_proof_may_be_in_any_form": make_reading(False),
        },
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "The definition says what an OVD 'means', so it is closed: a listed "
            "document is one and any other is not. 'Containing details of name "
            "and address' qualifies the National Population Register letter "
            "only: provisos (b) and (d) speak of OVDs without a current address "
            "or any address. Documents deemed OVDs for proof of address are not "
            "OVDs in general."
        ),
    )
]
