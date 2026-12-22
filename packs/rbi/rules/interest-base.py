"""interest-base."""

from __future__ import annotations

from typing import Any

from common import ANCHOR, CC_2024, CC_2024_FROM, CC_2025
from rulekit import Allowed, Rule, Var, at_most, cent_up, dec


def interest_base(effective: str, cite: str) -> Rule:
    """23(6): interest only on the outstanding amount adjusted for payments,
    refunds and reversed transactions. A ceiling: less interest is allowed.
    Rounding the last cent either way is allowed."""

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        base = x["outstanding"] - x["payments"] - x["refunds"] - x["reversals"]
        ceiling = cent_up(max(base, dec(0)) * x["rate_pct"] / 100)
        return {"interest": at_most(ceiling)}

    return Rule(
        id="interest-base",
        record="CC-09b-vi",
        cite=cite,
        effective=effective,
        inputs=(
            Var("outstanding", "amount"),
            Var("payments", "amount"),
            Var("refunds", "amount"),
            Var("reversals", "amount"),
            Var("rate_pct", "pct"),
        ),
        outputs=("interest",),
        readings={"adjusted outstanding": required},
        provisos={
            "only on the outstanding amount, adjusted for payments, refunds and "
            "reversed transactions": "payments"
        },
        probes=lambda: [
            {
                "outstanding": o,
                "payments": p,
                "refunds": r,
                "reversals": v,
                "rate_pct": rate,
            }
            for o in (dec(0), dec("1000.00"), dec("10000.00"))
            for p in (dec(0), dec("400.00"))
            for r in (dec(0), dec("250.00"))
            for v in (dec(0), dec("99.99"))
            for rate in (dec("0"), dec("2.00"), dec("3.50"))
        ],
    )


VERSIONS = [
    interest_base(CC_2024_FROM, f"{CC_2024}, para 9(b)(vi)"),
    interest_base(ANCHOR, f"{CC_2025}, para 23(6)"),
]
