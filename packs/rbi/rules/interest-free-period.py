"""interest-free-period."""

from __future__ import annotations

import datetime as dt
from typing import Any

from common import ANCHOR, CC_2022, CC_2022_FROM, CC_2025
from rulekit import NOT_COUNTED, Allowed, Rule, Var, at_least, by_counting, date_pairs


def interest_free_period(effective: str, cite: str) -> Rule:
    """24 (10(a) before): at least a fortnight to pay before interest starts."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        days = 14 if c == NOT_COUNTED else 13
        return {"due_date": at_least(x["statement_date"] + dt.timedelta(days=days))}

    return Rule(
        id="interest-free-period",
        record="CC-10a",
        cite=cite,
        effective=effective,
        inputs=(Var("statement_date", "date"),),
        outputs=("due_date",),
        readings=by_counting(required),
        probes=lambda: [{"statement_date": s} for s, _ in date_pairs([0])],
        provisos={
            "without delay": "omitted: when a bill is sent is not visible in a run"
        },
        notes="A fortnight is 14 days; counting the statement day, the due date "
        "may be 13 days after it.",
    )


VERSIONS = [
    interest_free_period(CC_2022_FROM, f"{CC_2022}, para 10(a)"),
    interest_free_period(ANCHOR, f"{CC_2025}, para 24"),
]
