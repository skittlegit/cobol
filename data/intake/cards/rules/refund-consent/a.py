from rulekit import Rule, Var, exactly

from decimal import Decimal
from itertools import product

ORIGINS = (
    "cardholder_overpayment",
    "failed_transaction",
    "other_similar_transaction",
    "refund",
    "reversed_transaction",
)
COVERED = (
    "failed_transaction",
    "other_similar_transaction",
    "refund",
    "reversed_transaction",
)


def cut_off(limit):
    """One percent of the credit limit or Rs 5000, whichever is lower."""
    return min(limit * Decimal("0.01"), Decimal("5000"))


def make_reading(cut_off_applies, request_displaces):
    def reading(x):
        if x["credit_origin"] not in COVERED or not x["transaction_paid"]:
            return {}
        if x["credit_amount"] <= 0:
            return {}
        if cut_off_applies and x["credit_amount"] <= cut_off(x["credit_limit"]):
            return {}
        if request_displaces and x["bank_reversal_requested"]:
            return {}
        return {"consent_sought": exactly(True)}

    return reading


READINGS = {
    f"{scope}; {request}": make_reading(applies, displaces)
    for (scope, applies), (request, displaces) in product(
        (
            ("in line with paragraph 31 brings in its cut-off", True),
            ("consent for every refund once the dues are cleared", False),
        ),
        (
            ("a request for the bank account leaves nothing to consent to", True),
            ("consent is sought even if the bank account was requested", False),
        ),
    )
}


def probes():
    base = {
        "credit_origin": "refund",
        "credit_amount": Decimal("6000"),
        "credit_limit": Decimal("200000"),
        "transaction_paid": True,
        "bank_reversal_requested": False,
    }
    out = []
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
    for origin in ORIGINS:
        for paid in (True, False):
            for requested in (True, False):
                out.append(
                    {
                        **base,
                        "credit_origin": origin,
                        "transaction_paid": paid,
                        "bank_reversal_requested": requested,
                    }
                )
    # a request for a credit below the cut-off
    out.append(
        {**base, "credit_amount": Decimal("500"), "bank_reversal_requested": True}
    )
    return out


VERSIONS: list[Rule] = [
    Rule(
        id="refund-consent",
        record="31#7",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 31, Illustration, Scenario 3"
        ),
        effective="2025-11-28",
        inputs=(
            Var("credit_origin", "enum", ORIGINS),
            Var("credit_amount", "amount"),
            Var("credit_limit", "amount"),
            Var("transaction_paid", "bool"),
            Var("bank_reversal_requested", "bool"),
        ),
        outputs=("consent_sought",),
        readings=READINGS,
        probes=probes,
        valid=lambda x: x["credit_amount"] >= 0 and x["credit_limit"] >= 0,
        source="primary",
        notes=(
            "A credit from the cardholder's own overpayment is not a refund, "
            "failed, reversed or similar transaction. Asking when it is not "
            "required is allowed."
        ),
    )
]
