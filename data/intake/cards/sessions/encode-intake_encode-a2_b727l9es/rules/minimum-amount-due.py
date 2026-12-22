from decimal import ROUND_HALF_UP, Decimal

from rulekit import Rule, Var, at_least


def month_charges(x):
    return x["interest_for_month"] + x["taxes_and_other_charges"]


def exact_floor(x):
    return {"minimum_amount_due": at_least(month_charges(x))}


def floor_to_the_paisa(x):
    floor = month_charges(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {"minimum_amount_due": at_least(floor)}


def valid(x):
    return x["interest_for_month"] >= 0 and x["taxes_and_other_charges"] >= 0


def probes():
    return [
        {
            "interest_for_month": Decimal(interest),
            "taxes_and_other_charges": Decimal(charges),
        }
        for interest, charges in (
            ("200", "50"),
            ("199.99", "50"),
            ("200.01", "50"),
            ("200.49", "50"),
            ("200.50", "50"),
            ("200.004", "50"),
            ("200.005", "50"),
            ("200", "0"),
            ("0", "50"),
            ("0.01", "0"),
            ("0", "0"),
        )
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="minimum-amount-due",
        record="23#7",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 23(2) and Illustration"
        ),
        effective="2025-11-28",
        inputs=(
            Var("interest_for_month", "amount"),
            Var("taxes_and_other_charges", "amount"),
        ),
        outputs=("minimum_amount_due",),
        readings={
            "the minimum covers the month's interest and charges exactly": exact_floor,
            "the month's interest and charges are taken to the nearest paisa": (
                floor_to_the_paisa
            ),
        },
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "Encodes 23#7 and 23#9. The 250 rupees is an indicative figure, the sum "
            "of the illustration's interest and charges, not a fixed floor. Rounding "
            "down to a whole rupee would leave a part to be capitalised."
        ),
    )
]
