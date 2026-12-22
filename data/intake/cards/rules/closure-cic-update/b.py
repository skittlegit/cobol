from datetime import date, timedelta

from rulekit import Rule, Var, at_most

REASONS = ("cardholder_request", "card_not_used")


def _reading(days_after_closure, every_closure):
    """every_closure: "the closure of card account" covers a closure for any
    reason; otherwise only the closure of an unused card, which is what
    paragraph 20 is about (paragraph 19 sets no time for the others)."""

    def reading(x):
        if x["closure_reason"] == "card_not_used" or every_closure:
            last_day = x["closure_date"] + timedelta(days=days_after_closure)
            return {"cic_update_date": at_most(last_day)}
        return {}

    return reading


def probes():
    closures = (
        date(2025, 11, 28),  # the day the Directions took effect
        date(2025, 12, 2),  # 30 days on is 1 January
        date(2026, 1, 30),  # the period runs through a 28-day February
        date(2026, 1, 31),
        date(2026, 4, 1),  # 30-day month
        date(2028, 1, 31),  # the period runs through a 29-day February
        date(2028, 2, 29),
    )
    return [
        {"closure_date": closure, "closure_reason": reason}
        for closure in closures
        for reason in REASONS
    ]


VERSIONS = [
    Rule(
        id="closure-cic-update",
        record="20#3",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 20"
        ),
        effective="2025-11-28",
        inputs=(
            Var("closure_date", "date"),
            Var("closure_reason", "enum", REASONS),
        ),
        outputs=("cic_update_date",),
        readings={
            "unused_cards_only_day_after_closure_is_day_1": _reading(30, False),
            "unused_cards_only_closure_day_is_day_1": _reading(29, False),
            "every_closure_day_after_closure_is_day_1": _reading(30, True),
            "every_closure_closure_day_is_day_1": _reading(29, True),
        },
        probes=probes,
        source="primary",
        notes="The text does not say what the 30 days run from; closure is assumed.",
    )
]
