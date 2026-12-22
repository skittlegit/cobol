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


def _reading(consents_allowing_charge):
    def read(x):
        # Paragraph 12(5)(ii): interest, charges and fees are not counted.
        overlimit = x["used_before"] + x["transaction_amount"] > x["credit_limit"]
        consent = x["overlimit_consent"]
        required = {}
        if overlimit and consent != "explicit_before_transaction":
            required["transaction_approved"] = exactly(False)
        if not overlimit or consent not in consents_allowing_charge:
            required["overlimit_charge"] = at_most(ZERO)
        return required

    return read


def _probes():
    usage = (
        # used before, transaction; the limit is 100000
        ("90000.00", "9999.99"),
        ("90000.00", "10000.00"),
        ("90000.00", "10000.01"),
        ("100000.00", "0.01"),
        ("0", "100000.00"),
        ("0", "100000.01"),
    )
    return [
        {
            "credit_limit": Decimal("100000.00"),
            "used_before": Decimal(used),
            "interest_and_charges": Decimal(interest),
            "transaction_amount": Decimal(transaction),
            "overlimit_consent": consent,
        }
        for (used, transaction), interest, consent in product(
            usage, ("0", "0.01", "5000.00"), CONSENTS
        )
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="overlimit-use",
        record="12#8",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 12(5) and its Explanation (i) and (ii)"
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
            "an overlimit charge needs explicit consent given before the transaction": _reading(
                ("explicit_before_transaction",)
            ),
            "an overlimit charge needs explicit consent, even if given after the transaction": _reading(
                ("explicit_before_transaction", "explicit_after_transaction")
            ),
        },
        probes=_probes,
        valid=lambda x: (
            x["credit_limit"] > 0
            and x["used_before"] >= 0
            and x["interest_and_charges"] >= 0
            and x["transaction_amount"] > 0
        ),
        invariant_to=("interest_and_charges",),
        invariant_outputs=("transaction_approved", "overlimit_charge"),
        source="primary",
        notes=(
            "Use up to exactly the limit is not beyond it. Declining a transaction "
            "within the limit is not itself forbidden, but the decision must not "
            "turn on interest, charges or fees."
        ),
    )
]
