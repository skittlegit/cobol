from rulekit import Rule, Var, exactly

from decimal import Decimal

SOURCES = (
    "refund",
    "other",
    "failed_transaction",
    "reversed_transaction",
    "similar_transaction",
)
COVERED = ("refund", "failed_transaction", "reversed_transaction", "similar_transaction")


def cut_off(limit):
    """One percent of the credit limit or Rs 5000, whichever is lower."""
    return min(limit * Decimal("0.01"), Decimal("5000"))


def consent_for_credit_above_cut_off(x):
    if (
        x["credit_source"] in COVERED
        and x["payment_already_made"]
        and x["credit_amount"] > cut_off(x["credit_limit"])
    ):
        return {"consent_sought": exactly(True)}
    return {}  # asking when it is not required is allowed


def probes():
    base = {
        "credit_amount": Decimal("1000.01"),
        "credit_limit": Decimal("100000"),
        "credit_source": "refund",
        "payment_already_made": True,
    }
    out = []
    # (limit, cut-off): one percent governs, both equal, Rs 5000 governs
    for limit, cut in (
        ("100000", "1000"),
        ("499999", "4999.99"),
        ("500000", "5000"),
        ("500001", "5000"),
        ("1000000", "5000"),
    ):
        for step in ("-0.01", "0", "0.01"):
            out.append(
                {
                    **base,
                    "credit_limit": Decimal(limit),
                    "credit_amount": Decimal(cut) + Decimal(step),
                }
            )
    # between Rs 5000 and one percent of a high limit
    out.append(
        {**base, "credit_limit": Decimal("1000000"), "credit_amount": Decimal("9000")}
    )
    # between one percent of a low limit and Rs 5000
    out.append({**base, "credit_amount": Decimal("3000")})
    for source in SOURCES:
        for paid in (True, False):
            out.append({**base, "credit_source": source, "payment_already_made": paid})
    return out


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
            Var("credit_source", "enum", SOURCES),
            Var("payment_already_made", "bool"),
        ),
        outputs=("consent_sought",),
        readings={
            "consent is needed when the credit is more than the cut-off": (
                consent_for_credit_above_cut_off
            ),
        },
        probes=probes,
        valid=lambda x: x["credit_amount"] >= 0 and x["credit_limit"] >= 0,
        source="primary",
        notes=(
            "'Beyond' the cut-off is strictly more than it. A credit from any "
            "other source, or one not yet paid for, is outside the clause."
        ),
    )
]
