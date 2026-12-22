from rulekit import Rule, Var, at_most, exactly

from decimal import Decimal
from itertools import product

CONSENTS = (
    "explicit_before_transaction",
    "explicit_after_transaction",
    "implied",
    "none",
)

ZERO = Decimal("0")


def make_reading(consents_allowing_charge):
    def reading(x):
        # Paragraph 12(5)(ii): interest, charges and fees are not limit usage.
        overlimit = x["used_before"] + x["transaction_amount"] > x["credit_limit"]
        required = {}
        if overlimit and x["overlimit_consent"] != "explicit_before_transaction":
            required["transaction_approved"] = exactly(False)
        if not overlimit or x["overlimit_consent"] not in consents_allowing_charge:
            required["overlimit_charge"] = at_most(ZERO)
        return required

    return reading


def probes():
    # credit limit, used before, interest and charges, transaction
    amounts = [
        ("50000.00", "0", "0", "49999.99"),
        ("50000.00", "0", "0", "50000.00"),
        ("50000.00", "0", "0", "50000.01"),
        ("50000.00", "45000.00", "0", "4999.99"),
        ("50000.00", "45000.00", "0", "5000.00"),
        ("50000.00", "45000.00", "0", "5000.01"),
        ("50000.00", "45000.00", "1000.00", "4000.00"),
        ("50000.00", "45000.00", "1000.00", "4000.01"),
        ("50000.00", "45000.00", "1000.00", "5000.00"),
        ("50000.00", "45000.00", "1000.00", "5000.01"),
        ("50000.00", "45000.00", "6000.00", "100.00"),
        ("50000.00", "50000.00", "0", "0.01"),
        ("50000.00", "51000.00", "0", "100.00"),
    ]
    return [
        {
            "credit_limit": Decimal(limit),
            "used_before": Decimal(used),
            "interest_and_charges": Decimal(interest),
            "transaction_amount": Decimal(transaction),
            "overlimit_consent": consent,
        }
        for (limit, used, interest, transaction), consent in product(amounts, CONSENTS)
    ]


def valid(x):
    return (
        x["credit_limit"] >= 0
        and x["used_before"] >= 0
        and x["interest_and_charges"] >= 0
        and x["transaction_amount"] > 0
    )


VERSIONS: list[Rule] = [
    Rule(
        id="overlimit-use",
        record="12#8",
        cite=(
            "Paragraph 12(5) and its Explanation (i) and (ii), RBI (Commercial Banks "
            "- Credit Cards and Debit Cards: Issuance and Conduct) Directions, 2025"
        ),
        effective="2025-11-28",
        inputs=(
            Var("credit_limit", "amount"),
            Var("used_before", "amount"),
            Var("interest_and_charges", "amount"),
            Var("transaction_amount", "amount"),
            Var("overlimit_consent", "enum", CONSENTS),
        ),
        outputs=("transaction_approved", "overlimit_charge"),
        readings={
            "an overlimit charge needs explicit consent given before the transaction": (
                make_reading(("explicit_before_transaction",))
            ),
            "an overlimit charge needs explicit consent, even if given after the "
            "transaction": make_reading(
                ("explicit_before_transaction", "explicit_after_transaction")
            ),
        },
        probes=probes,
        valid=valid,
        invariant_to=("interest_and_charges",),
        invariant_outputs=("transaction_approved", "overlimit_charge"),
        source="primary",
        notes=(
            "Use up to exactly the limit is not beyond it. The text does not oblige "
            "the card-issuer to approve any transaction, so declining is allowed."
        ),
    )
]
