from datetime import date, timedelta
from itertools import product

from rulekit import Rule, Var, at_most

REASONS = ("cardholder_request", "card_not_used")

# Days from the closure to the last day in time.
COUNTS = {
    "30 days are counted from the day after closure": 30,
    "the day of closure is the first of the 30 days": 29,
}
SCOPES = {
    "the limit covers only cards closed for non-use": ("card_not_used",),
    "the limit covers every closure of a card account": REASONS,
}


def reading(days, reasons):
    def read(x):
        if x["closure_reason"] not in reasons:
            return {}
        return {"cic_update_date": at_most(x["closure_date"] + timedelta(days=days))}

    return read


def probes():
    return [
        {"closure_date": closed, "closure_reason": reason}
        for closed in (
            date(2025, 12, 15),
            date(2026, 1, 1),
            date(2026, 1, 31),
            date(2028, 2, 1),
        )
        for reason in REASONS
    ]


VERSIONS: list[Rule] = [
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
            f"{count}; {scope}": reading(COUNTS[count], SCOPES[scope])
            for count, scope in product(COUNTS, SCOPES)
        },
        probes=probes,
        source="primary",
        notes=(
            "Paragraph 19, on closure at the cardholder's request, requires a report "
            "to CICs but sets no time for it."
        ),
    )
]
