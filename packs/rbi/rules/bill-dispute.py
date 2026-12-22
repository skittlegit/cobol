"""bill-dispute."""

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


def bill_dispute(effective: str, cite: str) -> Rule:
    """25 (10(b) before): explain a protested bill within 30 days of the
    complaint. A program ageing disputes must flag one past that unexplained."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        days = (x["check_date"] - x["complaint_date"]).days
        if not x["explained"] and passed(days, 30, c):
            return {"overdue": exactly(True)}
        return {"overdue": ANYTHING}

    return Rule(
        id="bill-dispute",
        record="CC-10b",
        cite=cite,
        effective=effective,
        inputs=(
            Var("complaint_date", "date"),
            Var("check_date", "date"),
            Var("explained", "bool"),
        ),
        outputs=("overdue",),
        readings=by_counting(required),
        probes=lambda: [
            {"complaint_date": a, "check_date": b, "explained": e}
            for a, b in date_pairs((0, 28, 29, 30, 31, 32), years=(2027, 2028))
            for e in (False, True)
        ],
        valid=lambda x: x["check_date"] >= x["complaint_date"],
    )


VERSIONS = [
    bill_dispute(CC_2022_FROM, f"{CC_2022}, para 10(b)"),
    bill_dispute(ANCHOR, f"{CC_2025}, para 25"),
]
