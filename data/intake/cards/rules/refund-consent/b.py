from rulekit import Rule, Var, exactly

from decimal import Decimal

COVERED = (
    "refund",
    "failed_transaction",
    "reversed_transaction",
    "other_similar_transaction",
)


def _cut_off(limit):
    """One percent of the credit limit or Rs 5000, whichever is lower."""
    return min(limit * Decimal("0.01"), Decimal("5000"))


def _reading(cut_off_applies, request_ends_need):
    def reading(x):
        if not x["transaction_paid"] or x["credit_origin"] not in COVERED:
            return {}
        if cut_off_applies and x["credit_amount"] <= _cut_off(x["credit_limit"]):
            return {}
        if request_ends_need and x["bank_reversal_requested"]:
            return {}
        return {"consent_sought": exactly(True)}

    return reading


def _probes():
    def case(amount, limit="100000", origin="refund", paid=True, requested=False):
        return {
            "credit_origin": origin,
            "credit_amount": Decimal(amount),
            "credit_limit": Decimal(limit),
            "transaction_paid": paid,
            "bank_reversal_requested": requested,
        }

    cases = [
        case("999.99"),
        case("1000"),
        case("1000.01"),
        case("4999", "499900"),
        case("4999.01", "499900"),
        case("5000", "500000"),
        case("5000.01", "500000"),
        case("4999.99", "600000"),
        case("5000", "600000"),
        case("5000.01", "600000"),
        case("6000.01", "600000"),
    ]
    for origin in COVERED + ("cardholder_overpayment",):
        for paid in (True, False):
            for requested in (True, False):
                cases.append(case("2000", "100000", origin, paid, requested))
                cases.append(case("500", "100000", origin, paid, requested))
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="refund-consent",
        record="31#7",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 31, Scenario 3"
        ),
        effective="2025-11-28",
        inputs=(
            Var(
                "credit_origin",
                "enum",
                (
                    "cardholder_overpayment",
                    "failed_transaction",
                    "other_similar_transaction",
                    "refund",
                    "reversed_transaction",
                ),
            ),
            Var("credit_amount", "amount"),
            Var("credit_limit", "amount"),
            Var("transaction_paid", "bool"),
            Var("bank_reversal_requested", "bool"),
        ),
        outputs=("consent_sought",),
        readings={
            "consent only beyond the cut-off; "
            "none needed once the cardholder asks for the bank account": _reading(True, True),
            "consent only beyond the cut-off; "
            "needed even if the cardholder asks for the bank account": _reading(True, False),
            "consent for any amount once the dues are cleared; "
            "none needed once the cardholder asks for the bank account": _reading(False, True),
            "consent for any amount once the dues are cleared; "
            "needed even if the cardholder asks for the bank account": _reading(False, False),
        },
        probes=_probes,
        valid=lambda x: x["credit_amount"] > 0 and x["credit_limit"] > 0,
        source="primary",
        notes=(
            "Scenario 3 illustrates paragraph 31, so similar transactions are "
            "covered as they are there. Asking when not required is allowed."
        ),
    )
]
