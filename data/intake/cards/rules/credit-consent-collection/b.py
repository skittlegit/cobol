from rulekit import Allowed, Rule, Var, one_of

from datetime import date, timedelta
from decimal import Decimal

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


def _none_or_between(first, last):
    # No consent at all is allowed here: the credit then goes to the bank account.
    return Allowed(
        lambda value: value is None or first <= value <= last,
        f"empty, or from {first} to {last}",
    )


def _reading(credit_day_counts, either_side, agreement_replaces):
    def reading(x):
        if not _consent_needed(x):
            return {}
        span = timedelta(days=6 if credit_day_counts else 7)
        credit = x["credit_date"]
        first = credit - span if either_side else credit
        last = credit + span
        if (
            agreement_replaces
            and x["entity_fully_liable"]
            and x["agreed_adjustment_date"] is not None
        ):
            last = x["agreed_adjustment_date"]
        return {
            "consent_date": _none_or_between(first, last),
            "consent_channel": one_of("email", "sms", "none"),
        }

    return reading


def _readings():
    readings = {}
    for credit_day_counts, count in (
        (False, "seven days counted from the day after the credit"),
        (True, "day of the credit is the first of the seven days"),
    ):
        for either_side, side in (
            (False, "consent must follow the credit"),
            (True, "consent may also come within seven days before the credit"),
        ):
            for agreement_replaces, agreement in (
                (True, "a paragraph 32 agreement replaces the seven days"),
                (False, "a paragraph 32 agreement leaves the seven days in place"),
            ):
                readings[f"{count}; {side}; {agreement}"] = _reading(
                    credit_day_counts, either_side, agreement_replaces
                )
    return readings


def _probes():
    day = date(2026, 3, 10)

    def case(
        amount="2000",
        limit="100000",
        source="refund",
        paid=True,
        credit=day,
        entity=False,
        agreed=None,
    ):
        return {
            "credit_amount": Decimal(amount),
            "credit_limit": Decimal(limit),
            "credit_source": source,
            "payment_already_made": paid,
            "credit_date": credit,
            "entity_fully_liable": entity,
            "agreed_adjustment_date": agreed,
        }

    cases = [
        case(amount="999.99"),
        case(amount="1000"),
        case(amount="1000.01"),
        case(amount="4999.99", limit="600000"),
        case(amount="5000", limit="600000"),
        case(amount="5000.01", limit="600000"),
        case(amount="5000", limit="500000"),
        case(amount="5000.01", limit="500000"),
        case(paid=False),
        case(entity=True),
        # the seven days run over a month end, a leap day and a year end
        case(credit=date(2026, 2, 25)),
        case(credit=date(2028, 2, 25)),
        case(credit=date(2026, 12, 28)),
    ]
    for source in COVERED + ("other",):
        cases.append(case(source=source))
    for days in (0, 5, 6, 7, 8, 30):
        agreed = day + timedelta(days=days)
        cases.append(case(entity=True, agreed=agreed))
        cases.append(case(entity=False, agreed=agreed))
    return cases


def _valid(x):
    agreed = x["agreed_adjustment_date"]
    return (
        x["credit_amount"] > 0
        and x["credit_limit"] > 0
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
            Var("entity_fully_liable", "bool"),
            Var("agreed_adjustment_date", "date"),
        ),
        outputs=("consent_date", "consent_channel"),
        readings=_readings(),
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "'The consent' is the one paragraph 31 requires, so a consent taken "
            "where none is required is not constrained. The days are calendar "
            "days: the same paragraph says 'working days' where it means them."
        ),
    )
]
