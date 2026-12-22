from rulekit import Rule, Var, exactly

from decimal import Decimal

ZERO = Decimal("0")


def excess_credit_shown_as_negative(x):
    return {"total_amount_due": exactly(x["amount_payable"] - x["credit_received"])}


def excess_credit_shown_as_nil(x):
    net = x["amount_payable"] - x["credit_received"]
    return {"total_amount_due": exactly(max(net, ZERO))}


def probes():
    pairs = [
        ("0", "0"),
        ("0", "100.00"),
        ("0.01", "0"),
        ("10000.00", "0"),
        ("10000.00", "0.01"),
        ("10000.00", "2500.50"),
        ("10000.00", "9999.99"),
        ("10000.00", "10000.00"),
        ("10000.00", "10000.01"),
        ("10000.00", "12000.00"),
        ("12345.67", "345.68"),
    ]
    return [
        {"amount_payable": Decimal(payable), "credit_received": Decimal(credit)}
        for payable, credit in pairs
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="total-amount-due",
        record="5#21",
        cite=(
            "Paragraph 5(21), RBI (Commercial Banks - Credit Cards and Debit Cards: "
            "Issuance and Conduct) Directions, 2025"
        ),
        effective="2025-11-28",
        inputs=(
            Var("amount_payable", "amount"),
            Var("credit_received", "amount"),
        ),
        outputs=("total_amount_due",),
        readings={
            "credit above the amount payable gives a negative total": (
                excess_credit_shown_as_negative
            ),
            "nothing is payable once credit covers the amount, so the total is nil": (
                excess_credit_shown_as_nil
            ),
        },
        probes=probes,
        valid=lambda x: x["amount_payable"] >= 0 and x["credit_received"] >= 0,
        source="primary",
        notes=(
            "A definition, so the amount is exact in both directions. The text "
            "provides for no rounding and a subtraction needs none."
        ),
    )
]
