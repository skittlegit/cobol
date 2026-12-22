from rulekit import Rule, Var, exactly

from decimal import Decimal

TEN = Decimal("10")
FIFTEEN = Decimal("15")
SHARE_INPUTS = ("shares_pct", "capital_pct", "profits_pct", "property_pct")
# The holdings that count for each customer type, and what they must exceed.
OWNERSHIP = {
    "company": (("shares_pct", "capital_pct", "profits_pct"), TEN),
    "partnership_firm": (("capital_pct", "profits_pct"), TEN),
    "unincorporated_association": (
        ("property_pct", "capital_pct", "profits_pct"),
        FIFTEEN,
    ),
    "body_of_individuals": (("property_pct", "capital_pct", "profits_pct"), FIFTEEN),
    "society": (("property_pct", "capital_pct", "profits_pct"), FIFTEEN),
}


def _reading(directors_right_counts_for):
    def reading(x):
        customer = x["customer_type"]
        holdings, threshold = OWNERSHIP[customer]
        owns = any(x[name] > threshold for name in holdings)
        # Sub-clause (c) has no control limb.
        controls = customer in ("company", "partnership_firm") and (
            x["can_control_management_or_policy"]
            or x["has_other_control"]
            or (
                x["can_appoint_majority_directors"]
                and customer in directors_right_counts_for
            )
        )
        fallback = (
            x["is_senior_managing_official"] and not x["owner_otherwise_identified"]
        )
        is_owner = x["is_natural_person"] and (owns or controls or fallback)
        return {"is_beneficial_owner": exactly(bool(is_owner))}

    return reading


def _valid(x):
    return all(0 <= x[name] <= 100 for name in SHARE_INPUTS)


def _case(customer, **changes):
    case = {
        "customer_type": customer,
        "is_natural_person": True,
        "shares_pct": Decimal("0"),
        "capital_pct": Decimal("0"),
        "profits_pct": Decimal("0"),
        "property_pct": Decimal("0"),
        "can_appoint_majority_directors": False,
        "can_control_management_or_policy": False,
        "has_other_control": False,
        "is_senior_managing_official": False,
        "owner_otherwise_identified": True,
    }
    case.update(changes)
    return case


def probes():
    cases = []
    for customer in OWNERSHIP:
        cases.append(_case(customer))
        for name in SHARE_INPUTS:
            for share in ("9.99", "10", "10.01", "14.99", "15", "15.01"):
                cases.append(_case(customer, **{name: Decimal(share)}))
        for control in (
            "can_appoint_majority_directors",
            "can_control_management_or_policy",
            "has_other_control",
        ):
            cases.append(_case(customer, **{control: True}))
        for identified in (True, False):
            for official in (True, False):
                cases.append(
                    _case(
                        customer,
                        is_senior_managing_official=official,
                        owner_otherwise_identified=identified,
                    )
                )
        cases.append(
            _case(customer, is_natural_person=False, capital_pct=Decimal("50"))
        )
        cases.append(
            _case(
                customer,
                is_natural_person=False,
                is_senior_managing_official=True,
                owner_otherwise_identified=False,
            )
        )
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="beneficial-owner",
        record="5#4",
        cite="RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
        "paragraph 5(1)(iv)(a) to (c)",
        effective="2025-11-28",
        inputs=(
            Var("customer_type", "enum", tuple(OWNERSHIP)),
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
            "a right to appoint most directors is control of a company only": (
                _reading(("company",))
            ),
            "a right to appoint most directors is control of a partnership too, "
            "since its definition of control is not exhaustive": (
                _reading(("company", "partnership_firm"))
            ),
        },
        probes=probes,
        valid=_valid,
        marks={
            "shares_pct": (TEN,),
            "capital_pct": (TEN, FIFTEEN),
            "profits_pct": (TEN, FIFTEEN),
            "property_pct": (FIFTEEN,),
        },
        source="primary",
        notes="The senior managing official is the beneficial owner only where no "
        "natural person is identified under (a), (b) or (c).",
    )
]
