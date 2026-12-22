from rulekit import Rule, Var, exactly

from decimal import Decimal

CUSTOMER_TYPES = (
    "company",
    "partnership_firm",
    "unincorporated_association",
    "body_of_individuals",
    "society",
)
PCT_INPUTS = ("shares_pct", "capital_pct", "profits_pct", "property_pct")

# Which holdings count, and the percentage they must be more than.
OWNERSHIP = {
    "company": (("shares_pct", "capital_pct", "profits_pct"), Decimal(10)),
    "partnership_firm": (("capital_pct", "profits_pct"), Decimal(10)),
    "unincorporated_association": (
        ("property_pct", "capital_pct", "profits_pct"),
        Decimal(15),
    ),
    "body_of_individuals": (
        ("property_pct", "capital_pct", "profits_pct"),
        Decimal(15),
    ),
    "society": (("property_pct", "capital_pct", "profits_pct"), Decimal(15)),
}
# Limb (c) has no control test.
CONTROL_COUNTS = ("company", "partnership_firm")


def meets_ownership_or_control(x):
    holdings, threshold = OWNERSHIP[x["customer_type"]]
    if any(x[name] > threshold for name in holdings):
        return True
    return x["customer_type"] in CONTROL_COUNTS and (
        x["can_appoint_majority_directors"]
        or x["can_control_management_or_policy"]
        or x["has_other_control"]
    )


def by_limb_then_senior_official(x):
    if not x["is_natural_person"]:
        owner = False
    elif meets_ownership_or_control(x):
        owner = True
    else:
        owner = x["is_senior_managing_official"] and not x["owner_otherwise_identified"]
    return {"is_beneficial_owner": exactly(bool(owner))}


def valid(x):
    if any(not 0 <= x[name] <= 100 for name in PCT_INPUTS):
        return False
    # A partnership firm has neither shares nor directors.
    if x["customer_type"] == "partnership_firm" and (
        x["shares_pct"] > 0 or x["can_appoint_majority_directors"]
    ):
        return False
    return True


def case(customer_type, **changes):
    x = {
        "customer_type": customer_type,
        "is_natural_person": True,
        "shares_pct": Decimal(0),
        "capital_pct": Decimal(0),
        "profits_pct": Decimal(0),
        "property_pct": Decimal(0),
        "can_appoint_majority_directors": False,
        "can_control_management_or_policy": False,
        "has_other_control": False,
        "is_senior_managing_official": False,
        "owner_otherwise_identified": True,
    }
    x.update(changes)
    return x


def probes():
    cases = []
    for customer in CUSTOMER_TYPES:
        for name in PCT_INPUTS:
            for pct in ("9.99", "10", "10.01", "14.99", "15", "15.01"):
                cases.append(case(customer, **{name: Decimal(pct)}))
        for name in (
            "can_appoint_majority_directors",
            "can_control_management_or_policy",
            "has_other_control",
        ):
            cases.append(case(customer, **{name: True}))
        for official in (False, True):
            for identified in (False, True):
                cases.append(
                    case(
                        customer,
                        is_senior_managing_official=official,
                        owner_otherwise_identified=identified,
                    )
                )
        # Several holdings, each at or under the threshold.
        cases.append(case(customer, capital_pct=Decimal(10), profits_pct=Decimal(10)))
        # The same person, but not a natural person.
        cases.append(
            case(customer, is_natural_person=False, capital_pct=Decimal(60))
        )
        cases.append(
            case(
                customer,
                is_natural_person=False,
                can_control_management_or_policy=True,
                owner_otherwise_identified=False,
            )
        )
        # An owner who is also the senior managing official.
        cases.append(
            case(
                customer,
                capital_pct=Decimal(60),
                is_senior_managing_official=True,
            )
        )
    return [x for x in cases if valid(x)]


VERSIONS: list[Rule] = [
    Rule(
        id="beneficial-owner",
        record="5#4",
        cite=(
            "RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
            "paragraph 5(1)(iv)(a) to (c)"
        ),
        effective="2025-11-28",
        inputs=(
            Var("customer_type", "enum", CUSTOMER_TYPES),
            Var("is_natural_person", "bool"),
            Var("shares_pct", "pct"),
            Var("capital_pct", "pct"),
            Var("profits_pct", "pct"),
            Var("property_pct", "pct"),
            Var("can_appoint_majority_directors", "bool"),
            Var("can_control_management_or_policy", "bool"),
            Var("has_other_control", "bool"),
            Var("is_senior_managing_official", "bool"),
            Var("owner_otherwise_identified", "bool"),
        ),
        outputs=("is_beneficial_owner",),
        readings={
            "ownership_or_control_by_limb_then_senior_official": (
                by_limb_then_senior_official
            ),
        },
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "The definition says who the beneficial owner 'is', so it is taken "
            "to settle both who is one and who is not. Each holding is tested "
            "on its own ('shares or capital or profits'); exactly 10 or 15 "
            "percent is not 'more than'. Limb (c), unlike (a) and (b), does not "
            "mention control."
        ),
    )
]
