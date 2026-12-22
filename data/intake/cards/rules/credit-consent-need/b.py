from rulekit import Rule, Var, exactly

from decimal import Decimal

COVERED = ("refund", "failed_transaction", "reversed_transaction", "similar_transaction")


def _cut_off(limit):
    """One percent of the credit limit or Rs 5000, whichever is lower."""
    return min(limit * Decimal("0.01"), Decimal("5000"))


def _consent_required_beyond_cut_off(x):
    if (
        x["payment_already_made"]
        and x["credit_source"] in COVERED
        and x["credit_amount"] > _cut_off(x["credit_limit"])
    ):
        return {"consent_sought": exactly(True)}
    # Asking when the text does not require it is not forbidden.
    return {}


def _probes():
    def case(amount, limit, source="refund", paid=True):
        return {
            "credit_amount": Decimal(amount),
            "credit_limit": Decimal(limit),
            "credit_source": source,
            "payment_already_made": paid,
        }

    cases = [
        # one percent is the lower limb
        case("999.99", "100000"),
        case("1000", "100000"),
        case("1000.01", "100000"),
        # one percent is not a whole number of rupees
        case("1234.56", "123456"),
        case("1234.57", "123456"),
        # the two limbs meet at a limit of 500000
        case("4999", "499900"),
        case("4999.01", "499900"),
        case("5000", "500000"),
        case("5000.01", "500000"),
        # Rs 5000 is the lower limb
        case("4999.99", "600000"),
        case("5000", "600000"),
        case("5000.01", "600000"),
        case("5500", "600000"),
        case("6000.01", "600000"),
    ]
    for source in COVERED + ("other",):
        for paid in (True, False):
            cases.append(case("2000", "100000", source, paid))
            cases.append(case("500", "100000", source, paid))
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="credit-consent-need",
        record="31#1",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 31"
        ),
        effective="2025-11-28",
        inputs=(
            Var("credit_amount", "amount"),
            Var("credit_limit", "amount"),
            Var(
                "credit_source",
                "enum",
                (
                    "refund",
                    "other",
                    "failed_transaction",
                    "reversed_transaction",
                    "similar_transaction",
                ),
            ),
            Var("payment_already_made", "bool"),
        ),
        outputs=("consent_sought",),
        readings={
            "consent is required only when the credit is more than the cut-off": (
                _consent_required_beyond_cut_off
            ),
        },
        probes=_probes,
        valid=lambda x: x["credit_amount"] > 0 and x["credit_limit"] > 0,
        source="primary",
        notes=(
            "'Beyond' the cut-off is taken as strictly more than it. The source "
            "'other' is outside the listed and similar transactions."
        ),
    )
]
