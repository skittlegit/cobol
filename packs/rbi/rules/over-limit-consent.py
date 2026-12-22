"""over-limit-consent."""

from __future__ import annotations

from typing import Any

from common import ANCHOR, CC_2022, CC_2022_FROM, CC_2025
from rulekit import ANYTHING, Allowed, Rule, Var, dec, exactly


def over_limit(effective: str, cite: str) -> Rule:
    """12(5): the limit is never breached without explicit consent."""

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        if x["projected_balance"] > x["credit_limit"] and not x["consent"]:
            return {"posted": exactly(False)}
        return {"posted": ANYTHING}

    return Rule(
        id="over-limit-consent",
        record="CC-06b-v",
        cite=cite,
        effective=effective,
        inputs=(
            Var("projected_balance", "amount"),
            Var("credit_limit", "amount"),
            Var("consent", "bool"),
        ),
        outputs=("posted",),
        readings={"never breached without consent": required},
        provisos={"without explicit consent": "consent"},
        probes=lambda: [
            {"projected_balance": limit + d, "credit_limit": limit, "consent": consent}
            for limit in (dec(0), dec(1), dec(5000), dec(250000))
            for d in (dec(-1), dec(0), dec(1))
            if limit + d >= 0
            for consent in (False, True)
        ],
    )


VERSIONS = [
    over_limit(CC_2022_FROM, f"{CC_2022}, para 6(b)(v)"),
    over_limit(ANCHOR, f"{CC_2025}, para 12(5)"),
]
