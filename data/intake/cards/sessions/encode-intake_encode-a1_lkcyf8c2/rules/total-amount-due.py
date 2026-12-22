from rulekit import Rule, Var, exactly

from decimal import Decimal

ZERO = Decimal("0")


def _net(x):
    return x["amount_payable"] - x["credit_received"]


def _credit_balance_shown(x):
    return {"total_amount_due": exactly(_net(x))}


def _never_below_zero(x):
    return {"total_amount_due": exactly(max(_net(x), ZERO))}


def _probes():
    pairs = [
        ("10000.00", "0"),
        ("10000.00", "0.01"),
        ("10000.00", "2500.50"),
        ("10000.00", "9999.99"),
        ("10000.00", "10000.00"),
        ("10000.00", "10000.01"),
        ("10000.00", "12000.00"),
        ("1234.56", "234.07"),
        ("0", "0"),
        ("0", "500.00"),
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
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 5(21)"
        ),
        effective="2025-11-28",
        inputs=(Var("amount_payable", "amount"), Var("credit_received", "amount")),
        outputs=("total_amount_due",),
        readings={
            "credit above the amount payable gives a negative total": _credit_balance_shown,
            "nothing is payable once credit covers the amount, so the total is 0": _never_below_zero,
        },
        probes=_probes,
        valid=lambda x: x["amount_payable"] >= 0 and x["credit_received"] >= 0,
        source="primary",
        notes=(
            "A definition, so the figure is fixed in both directions. The text "
            "gives no leave to round, and a difference of two amounts needs none."
        ),
    )
]
