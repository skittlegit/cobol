from rulekit import Rule, Var, exactly

from decimal import Decimal

CREDITS_LIMIT = Decimal("100000")


def _reading(x):
    total = x["year_credits_before"] + x["credit_amount"]
    if x["is_small_account"] and total > CREDITS_LIMIT:
        return {"credit_allowed": exactly(False)}
    return {}  # nothing obliges the bank to accept a credit within the limit


def _valid(x):
    return x["credit_amount"] > 0 and x["year_credits_before"] >= 0


def probes():
    amounts = [
        ("90000", "9999.99"),
        ("90000", "10000"),
        ("90000", "10000.01"),
        ("0", "99999.99"),
        ("0", "100000"),
        ("0", "100000.01"),
        ("99999.99", "0.01"),
        ("100000", "0.01"),
        ("100000.01", "1"),
    ]
    return [
        {
            "is_small_account": small,
            "year_credits_before": Decimal(before),
            "credit_amount": Decimal(amount),
        }
        for before, amount in amounts
        for small in (True, False)
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="small-account-credit",
        record="28#1",
        cite="RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
        "paragraph 28(1)",
        effective="2025-11-28",
        inputs=(
            Var("is_small_account", "bool"),
            Var("year_credits_before", "amount"),
            Var("credit_amount", "amount"),
        ),
        outputs=("credit_allowed",),
        readings={
            "credits of the financial year, this one included, may reach but not pass "
            "one lakh": _reading,
        },
        probes=probes,
        valid=_valid,
        source="primary",
        notes="The proviso for Government grants, welfare benefits and procurement "
        "payments relaxes 'this limit on balance' only, not the limit on credits. "
        "Paragraph 28(4)(iv) has the limit checked before the transaction.",
    )
]
