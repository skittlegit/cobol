from rulekit import Rule, Var, at_least

from datetime import date, timedelta
from decimal import Decimal
from itertools import product

COVERED = ("refund", "failed_transaction", "reversed_transaction", "similar_transaction")


def _cut_off(limit):
    """One percent of the credit limit or Rs 5000, whichever is lower."""
    return min(limit * Decimal("0.01"), Decimal("5000"))


def _consent_needed(x):
    return (
        x["payment_already_made"]
        and x["credit_source"] in COVERED
        and x["credit_amount"] > _cut_off(x["credit_limit"])
    )


def _reading(credit_day_counts, refusal_at_once, late_consent_counts, whole, agreement_replaces):
    def reading(x):
        if not _consent_needed(x):
            return {}
        agreed = (
            agreement_replaces
            and x["entity_fully_liable"]
            and x["agreed_adjustment_date"] is not None
        )
        if agreed:
            last = x["agreed_adjustment_date"]
        else:
            last = x["credit_date"] + timedelta(days=6 if credit_day_counts else 7)

        response = x["cardholder_response"]
        if response == "consent_given":
            due = not late_consent_counts and x["response_date"] > last
        elif response == "consent_refused":
            due = x["as_of_date"] > last or (refusal_at_once and not agreed)
        else:
            due = x["as_of_date"] > last
        if not due:
            return {}

        amount = x["credit_amount"]
        floor = amount if whole else amount - _cut_off(x["credit_limit"])
        return {"amount_to_bank": at_least(floor)}

    return reading


def _readings():
    counts = (
        (False, "seven days counted from the day after the credit"),
        (True, "day of the credit is the first of the seven days"),
    )
    refusals = (
        (True, "a refusal calls for reversal at once"),
        (False, "a refusal calls for reversal once the time for consent has run out"),
    )
    lates = (
        (True, "a late consent is still a consent"),
        (False, "a late consent is no consent"),
    )
    amounts = (
        (True, "the whole credit is reversed"),
        (False, "only the part beyond the cut-off must be reversed"),
    )
    agreements = (
        (True, "a paragraph 32 agreement replaces the seven days"),
        (False, "a paragraph 32 agreement leaves the seven days in place"),
    )
    readings = {}
    for choice in product(counts, refusals, lates, amounts, agreements):
        name = "; ".join(text for _, text in choice)
        readings[name] = _reading(*(flag for flag, _ in choice))
    return readings


def _probes():
    day = date(2026, 3, 10)

    def after(days):
        return day + timedelta(days=days)

    def case(
        amount="2000",
        limit="100000",
        source="refund",
        paid=True,
        response="no_response",
        responded=None,
        requested=False,
        entity=False,
        agreed=None,
        as_of=20,
    ):
        return {
            "credit_amount": Decimal(amount),
            "credit_limit": Decimal(limit),
            "credit_source": source,
            "payment_already_made": paid,
            "credit_date": day,
            "cardholder_response": response,
            "response_date": None if responded is None else after(responded),
            "reversal_requested": requested,
            "entity_fully_liable": entity,
            "agreed_adjustment_date": None if agreed is None else after(agreed),
            "as_of_date": after(as_of),
        }

    cases = [
        # the cut-off
        case(amount="999.99"),
        case(amount="1000"),
        case(amount="1000.01"),
        case(amount="4999.99", limit="600000"),
        case(amount="5000", limit="600000"),
        case(amount="5000.01", limit="600000"),
        case(amount="5000", limit="500000"),
        case(amount="5000.01", limit="500000"),
        case(paid=False),
        case(paid=False, requested=True),
        # a request, below and beyond the cut-off
        case(amount="500", requested=True),
        case(requested=True, as_of=2),
        case(requested=True),
        case(response="consent_refused", responded=2, requested=True, as_of=2),
        case(response="consent_given", responded=2, requested=True),
    ]
    for source in COVERED + ("other",):
        cases.append(case(source=source))
    # the end of the seven days, with no response
    for as_of in (0, 5, 6, 7, 8):
        cases.append(case(as_of=as_of))
    # a refusal inside and after the seven days
    for responded, as_of in ((2, 2), (2, 6), (2, 7), (2, 8), (8, 8)):
        cases.append(case(response="consent_refused", responded=responded, as_of=as_of))
    # consent in time and late
    for responded in (0, 5, 6, 7, 8):
        cases.append(case(response="consent_given", responded=responded))
    # an agreed last day, which counts only where the entity is fully liable
    for entity in (True, False):
        for as_of in (4, 8, 14, 15, 16):
            cases.append(case(entity=entity, agreed=15, as_of=as_of))
        for as_of in (3, 4, 6, 7, 8):
            cases.append(case(entity=entity, agreed=3, as_of=as_of))
        for as_of in (2, 15, 16):
            cases.append(
                case(
                    response="consent_refused",
                    responded=2,
                    entity=entity,
                    agreed=15,
                    as_of=as_of,
                )
            )
        for responded in (8, 15, 16):
            cases.append(
                case(response="consent_given", responded=responded, entity=entity, agreed=15)
            )
        cases.append(case(entity=entity, as_of=8))
    return cases


def _valid(x):
    credit, as_of = x["credit_date"], x["as_of_date"]
    responded, agreed = x["response_date"], x["agreed_adjustment_date"]
    if x["credit_amount"] <= 0 or x["credit_limit"] <= 0 or as_of < credit:
        return False
    if (x["cardholder_response"] == "no_response") != (responded is None):
        return False
    if responded is not None and not credit <= responded <= as_of:
        return False
    return agreed is None or agreed >= credit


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
            Var(
                "credit_source",
                "enum",
                (
                    "refund",
                    "other",
                    "failed_transaction",
                    "reversed_transaction",
                    "similar_transaction",
                ),
            ),
            Var("payment_already_made", "bool"),
            Var("credit_date", "date"),
            Var(
                "cardholder_response",
                "enum",
                ("consent_given", "consent_refused", "no_response"),
            ),
            Var("response_date", "date"),
            Var("reversal_requested", "bool"),
            Var("entity_fully_liable", "bool"),
            Var("agreed_adjustment_date", "date"),
            Var("as_of_date", "date"),
        ),
        outputs=("amount_to_bank",),
        readings=_readings(),
        probes=_probes,
        valid=_valid,
        omitted=(
            "31#4, reversal on request within three working days: the day of the "
            "request is not an input, so a request alone constrains nothing here",
        ),
        source="primary",
        notes=(
            "Moving a credit to the bank account where the text does not require "
            "it is not constrained."
        ),
    )
]
