from decimal import ROUND_HALF_DOWN, Decimal

from rulekit import Rule, Var, at_least

PAISA = Decimal("0.01")


def _month_charges(x):
    return x["interest_for_month"] + x["taxes_and_other_charges"]


def covers_interest_and_charges_exactly(x):
    return {"minimum_amount_due": at_least(_month_charges(x))}


def covers_interest_and_charges_to_the_nearest_paisa(x):
    """A statement cannot show less than a paisa; half a paisa may go either way."""
    floor = _month_charges(x).quantize(PAISA, rounding=ROUND_HALF_DOWN)
    return {"minimum_amount_due": at_least(floor)}


def probes():
    return [
        {
            "interest_for_month": Decimal(interest),
            "taxes_and_other_charges": Decimal(charges),
        }
        for interest, charges in (
            ("200", "50"),  # the text's illustration
            ("0", "0"),
            ("0.01", "0"),
            ("0", "0.01"),
            ("200", "0"),
            ("0", "50"),
            ("199.99", "50"),
            ("200.01", "50"),
            ("200.004", "50"),
            ("200.005", "50"),
            ("200.006", "50"),
            ("200.49", "50"),
            ("200.50", "50"),
            ("3456.78", "622.22"),
        )
    ]


def valid(x):
    return x["interest_for_month"] >= 0 and x["taxes_and_other_charges"] >= 0


VERSIONS = [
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
            "covers_interest_and_charges_exactly": covers_interest_and_charges_exactly,
            "covers_interest_and_charges_to_the_nearest_paisa": (
                covers_interest_and_charges_to_the_nearest_paisa
            ),
        },
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "Rs 250 is the illustration's indicative figure (200 interest + 50 tax "
            "and charges), not a fixed floor. Rounding down to a whole rupee is "
            "not a reading: it would leave part of the charges unpaid."
        ),
    )
]
