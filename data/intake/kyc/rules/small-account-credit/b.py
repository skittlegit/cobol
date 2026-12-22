from rulekit import Rule, Var, exactly

from decimal import Decimal

YEAR_CREDIT_LIMIT = Decimal(100000)


def total_including_this_credit_within_limit(x):
    if not x["is_small_account"]:
        return {}
    if x["year_credits_before"] + x["credit_amount"] > YEAR_CREDIT_LIMIT:
        return {"credit_allowed": exactly(False)}
    return {}  # within the limit the text does not say


def valid(x):
    return x["credit_amount"] > 0 and x["year_credits_before"] >= 0


def probes():
    amounts = (
        ("0", "99999.99"),
        ("0", "100000"),
        ("0", "100000.01"),
        ("60000", "39999.99"),
        ("60000", "40000"),
        ("60000", "40000.01"),
        ("99999.99", "0.01"),
        ("100000", "0.01"),
        ("100000.01", "1"),
    )
    return [
        {
            "is_small_account": small,
            "year_credits_before": Decimal(before),
            "credit_amount": Decimal(credit),
        }
        for small in (True, False)
        for before, credit in amounts
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="small-account-credit",
        record="28#1",
        cite=(
            "RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
            "paragraph 28(1)"
        ),
        effective="2025-11-28",
        inputs=(
            Var("is_small_account", "bool"),
            Var("year_credits_before", "amount"),
            Var("credit_amount", "amount"),
        ),
        outputs=("credit_allowed",),
        readings={
            "total_including_this_credit_within_limit": (
                total_including_this_credit_within_limit
            ),
        },
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "Paragraph 28(4)(iv) has the bank check the limit before it allows "
            "a transaction, so the credit itself is counted. The proviso on "
            "Government grants, welfare benefits and procurement payments "
            "relaxes the balance limit only."
        ),
    )
]
