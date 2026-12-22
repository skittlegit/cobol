from rulekit import Rule, Var, at_least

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
RESPONSES = ("consent_given", "consent_refused", "no_response")


def cut_off(limit):
    """One percent of the credit limit or Rs 5000, whichever is lower."""
    return min(limit * Decimal("0.01"), Decimal("5000"))


def consent_required(x):
    return (
        x["credit_source"] in COVERED
        and x["payment_already_made"]
        and x["credit_amount"] > cut_off(x["credit_limit"])
    )


def make_reading(days_after, late_consent_counts, refusal_acts_at_once, agreement_replaces):
    def reading(x):
        if not consent_required(x):
            return {}
        whole_credit = {"amount_to_bank": at_least(x["credit_amount"])}
        last = x["credit_date"] + timedelta(days=days_after)
        agreed = (
            agreement_replaces
            and x["entity_fully_liable"]
            and x["agreed_adjustment_date"] is not None
        )
        if agreed:
            last = x["agreed_adjustment_date"]
        response = x["cardholder_response"]
        if response == "consent_given":
            on = x["response_date"]
            if late_consent_counts or on is None or on <= last:
                return {}
        elif response == "consent_refused" and refusal_acts_at_once and not agreed:
            return whole_credit
        # No consent in time: due once the last day has passed.
        return whole_credit if x["as_of_date"] > last else {}

    return reading


READINGS = {
    f"{count}; {late}; {refusal}; {agreement}": make_reading(
        days, late_counts, at_once, replaces
    )
    for (count, days), (late, late_counts), (refusal, at_once), (
        agreement,
        replaces,
    ) in product(
        (
            ("seven days counted from the day after the credit", 7),
            ("seven days counted with the credit day as the first", 6),
        ),
        (
            ("consent after the period is still consent", True),
            ("consent after the period is no consent", False),
        ),
        (
            ("a refusal makes the reversal due at once", True),
            ("after a refusal the reversal is due when the period ends", False),
        ),
        (
            ("a business agreement replaces the period", True),
            ("a business agreement leaves the period in place", False),
        ),
    )
}


def probes():
    credit_day = date(2026, 3, 10)

    def day(n):
        return credit_day + timedelta(days=n)

    base = {
        "credit_amount": Decimal("6000"),
        "credit_limit": Decimal("200000"),
        "credit_source": "refund",
        "payment_already_made": True,
        "credit_date": credit_day,
        "cardholder_response": "no_response",
        "response_date": credit_day,  # not used when there is no response
        "reversal_requested": False,
        "entity_fully_liable": False,
        "agreed_adjustment_date": day(7),  # not used unless entity_fully_liable
        "as_of_date": day(8),
    }
    out = []
    # no response, around the end of the seven days
    for n in (0, 5, 6, 7, 8, 9, 30):
        out.append({**base, "as_of_date": day(n)})
    # the cut-off, on both of its limbs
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
    # consent and refusal, in time and late
    for response in ("consent_given", "consent_refused"):
        for answered in (0, 2, 6, 7, 8, 10):
            for seen in (answered, 7, 8, 12):
                if seen >= answered:
                    out.append(
                        {
                            **base,
                            "cardholder_response": response,
                            "response_date": day(answered),
                            "as_of_date": day(seen),
                        }
                    )
    # a request for the bank account, above and below the cut-off
    for response, answered in (
        ("no_response", credit_day),
        ("consent_given", day(2)),
        ("consent_refused", day(2)),
    ):
        for amount in ("6000", "500"):
            for seen in (3, 8):
                out.append(
                    {
                        **base,
                        "credit_amount": Decimal(amount),
                        "cardholder_response": response,
                        "response_date": answered,
                        "reversal_requested": True,
                        "as_of_date": day(seen),
                    }
                )
    # an agreed last day before and after the end of the seven days
    for liable in (True, False):
        for agreed in (3, 20):
            for seen in (3, 4, 7, 8, 19, 20, 21):
                out.append(
                    {
                        **base,
                        "entity_fully_liable": liable,
                        "agreed_adjustment_date": day(agreed),
                        "as_of_date": day(seen),
                    }
                )
    return out


def valid(x):
    agreed = x["agreed_adjustment_date"]
    answered = x["response_date"]
    if x["credit_amount"] < 0 or x["credit_limit"] < 0:
        return False
    if x["as_of_date"] < x["credit_date"]:
        return False
    if agreed is not None and agreed < x["credit_date"]:
        return False
    if x["cardholder_response"] == "no_response":
        return True  # response_date means nothing then
    return answered is not None and answered <= x["as_of_date"]


VERSIONS: list[Rule] = [
    Rule(
        id="credit-to-bank",
        record="31#3",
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
            Var("cardholder_response", "enum", RESPONSES),
            Var("response_date", "date"),
            Var("reversal_requested", "bool"),
            Var("entity_fully_liable", "bool"),
            Var("agreed_adjustment_date", "date"),
            Var("as_of_date", "date"),
        ),
        outputs=("amount_to_bank",),
        readings=READINGS,
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "What is reversed is 'the credit transaction', and the illustration "
            "says 'the refund amount', so the whole credit and not only the part "
            "above the cut-off. Moving money to the bank account sooner, or when "
            "the clause does not require it, is not forbidden. A request alone "
            "constrains nothing here: its three working days cannot be counted "
            "without the day it was received."
        ),
    )
]
