from rulekit import Allowed, Rule, Var, one_of

from datetime import date, timedelta
from decimal import Decimal
from itertools import product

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


def consent_required(x):
    return (
        x["credit_source"] in COVERED
        and x["payment_already_made"]
        and x["credit_amount"] > cut_off(x["credit_limit"])
    )


def none_or_between(first, last):
    """No consent at all is allowed: the credit then goes to the bank account."""
    if first is None:
        return Allowed(lambda d: d is None or d <= last, f"empty or <= {last}")
    return Allowed(
        lambda d: d is None or first <= d <= last, f"empty or {first} to {last}"
    )


def make_reading(days_after, early_allowed, agreement_replaces):
    def reading(x):
        if not consent_required(x):
            return {}
        last = x["credit_date"] + timedelta(days=days_after)
        if (
            agreement_replaces
            and x["entity_fully_liable"]
            and x["agreed_adjustment_date"] is not None
        ):
            last = x["agreed_adjustment_date"]
        first = None if early_allowed else x["credit_date"]
        return {
            "consent_date": none_or_between(first, last),
            "consent_channel": one_of("email", "sms", "none"),
        }

    return reading


READINGS = {
    f"{count}; {early}; {agreement}": make_reading(days, early_ok, replaces)
    for (count, days), (early, early_ok), (agreement, replaces) in product(
        (
            ("seven days counted from the day after the credit", 7),
            ("seven days counted with the credit day as the first", 6),
        ),
        (
            ("consent cannot come before the credit", False),
            ("seven days is only a deadline, earlier consent counts", True),
        ),
        (
            ("a business agreement replaces the seven days", True),
            ("a business agreement leaves the seven days in place", False),
        ),
    )
}


def probes():
    credit_day = date(2026, 3, 10)
    base = {
        "credit_amount": Decimal("6000"),
        "credit_limit": Decimal("200000"),
        "credit_source": "refund",
        "payment_already_made": True,
        "credit_date": credit_day,
        "entity_fully_liable": False,
        # not used unless entity_fully_liable
        "agreed_adjustment_date": credit_day + timedelta(days=7),
    }
    out = [base]
    for limit, cut in (("100000", "1000"), ("500000", "5000"), ("1000000", "5000")):
        for step in ("-0.01", "0", "0.01"):
            out.append(
                {
                    **base,
                    "credit_limit": Decimal(limit),
                    "credit_amount": Decimal(cut) + Decimal(step),
                }
            )
    for source in SOURCES:
        for paid in (True, False):
            out.append({**base, "credit_source": source, "payment_already_made": paid})
    # an agreed last day on either side of the seven days, with and without
    # the full business liability that lets the agreement count
    for liable in (True, False):
        for days in (0, 3, 5, 6, 7, 8, 30):
            out.append(
                {
                    **base,
                    "entity_fully_liable": liable,
                    "agreed_adjustment_date": credit_day + timedelta(days=days),
                }
            )
    # windows that cross a month end, a leap day and a year end
    for day in (date(2026, 1, 28), date(2028, 2, 25), date(2026, 12, 28)):
        out.append(
            {
                **base,
                "credit_date": day,
                "agreed_adjustment_date": day + timedelta(days=7),
            }
        )
    return out


def valid(x):
    agreed = x["agreed_adjustment_date"]
    return (
        x["credit_amount"] >= 0
        and x["credit_limit"] >= 0
        and (agreed is None or agreed >= x["credit_date"])
    )


VERSIONS: list[Rule] = [
    Rule(
        id="credit-consent-collection",
        record="31#2",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 31 (with paragraph 32)"
        ),
        effective="2025-11-28",
        inputs=(
            Var("credit_amount", "amount"),
            Var("credit_limit", "amount"),
            Var("credit_source", "enum", SOURCES),
            Var("payment_already_made", "bool"),
            Var("credit_date", "date"),
            Var("entity_fully_liable", "bool"),
            Var("agreed_adjustment_date", "date"),
        ),
        outputs=("consent_date", "consent_channel"),
        readings=READINGS,
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "The clause governs 'the consent' that paragraph 31 requires, so a "
            "credit that needs none is unconstrained. Obtaining no consent is "
            "not a breach here: the credit is then reversed to the bank account. "
            "Days are calendar days, since the paragraph says 'working days' "
            "where it means them."
        ),
    )
]
