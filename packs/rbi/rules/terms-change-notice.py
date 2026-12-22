"""terms-change-notice."""

from __future__ import annotations

from typing import Any

from common import ANCHOR, CC_2022, CC_2022_FROM, CC_2025
from rulekit import (
    ANYTHING,
    Allowed,
    Rule,
    Var,
    by_counting,
    date_pairs,
    exactly,
    passed,
)


def terms_change_notice(effective: str, cite: str) -> Rule:
    """79 (24(f) of the 2022 MD): the issuer may alter the terms, but only
    after 30 days' notice. Readings: the changed terms may apply from the
    30th day after the notice (the notice day counted) or the 31st (the
    30 days are clear days)."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        days = (x["txn_date"] - x["notice_date"]).days
        if not passed(days, 30, c):
            return {"new_terms": exactly(False)}
        return {"new_terms": ANYTHING}

    return Rule(
        id="terms-change-notice",
        edges=("notice_date->txn_date",),
        record="CC-terms-change",
        cite=cite,
        effective=effective,
        inputs=(Var("notice_date", "date"), Var("txn_date", "date")),
        outputs=("new_terms",),
        readings=by_counting(required),
        probes=lambda: [
            {"notice_date": a, "txn_date": b}
            for a, b in date_pairs((-1, 0, 1, 28, 29, 30, 31, 32, 60), years=(2027,))
        ],
        omitted=(
            (
                "the cardholder's withdrawal during the notice: a separate event the run "
                "does not see"
            ),
            "notice through every channel: form, not a date",
        ),
    )


VERSIONS = [
    terms_change_notice(CC_2022_FROM, f"{CC_2022}, para 24(f)"),
    terms_change_notice(ANCHOR, f"{CC_2025}, para 79"),
]
