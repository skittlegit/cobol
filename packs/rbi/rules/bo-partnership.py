"""bo-partnership."""

from __future__ import annotations

from typing import Any

from common import ANCHOR, KYC_2016, KYC_2025
from rulekit import ANYTHING, Allowed, Rule, Var, around, dec, exactly


def bo_partnership(effective: str, cite: str = "") -> Rule:
    """5(iv)(b) (3(a)(iv)(b) before): the beneficial owner of a partnership
    owns or is entitled to more than 10% of capital or profits (15% until
    the 2023-10-17 amendment)."""
    threshold = dec(15) if effective < "2023-10-17" else dec(10)
    if not cite:
        cite = (
            f"{KYC_2016}, sec 3(a)(iv)(b)"
            if effective < "2023-10-17"
            else f"{KYC_2025}, para 5(iv)(b)"
        )

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        owner = x["capital_pct"] > threshold or x["profit_pct"] > threshold
        return {"is_bo": exactly(True) if owner else ANYTHING}

    return Rule(
        id="bo-partnership",
        record="KYC-bo-threshold",
        cite=cite,
        effective=effective,
        inputs=(Var("capital_pct", "pct"), Var("profit_pct", "pct")),
        outputs=("is_bo",),
        readings={f"more than {threshold}%": required},
        probes=lambda: [
            {"capital_pct": a, "profit_pct": b}
            for a in around([threshold], dec("0.01")) + [dec(0), dec(100)]
            for b in [dec(0)] + around([threshold], dec("0.01"))
        ],
        valid=lambda x: x["capital_pct"] <= 100 and x["profit_pct"] <= 100,
        marks={"capital_pct": (threshold,), "profit_pct": (threshold,)},
        omitted=(
            (
                "control through other means (added 2023-10-17): not a quantity a "
                "run can test"
            ),
        ),
    )


VERSIONS = [
    # Earliest pinned text (2018-07-12), as for every KYC rule: the
    # 2016 issue itself is not pinned (A3).
    bo_partnership("2018-07-12", f"{KYC_2016}, sec 3(a)(iv)(b)"),
    bo_partnership("2023-10-17", f"{KYC_2016} as amended 2023-10-17, sec 3(a)(iv)(b)"),
    bo_partnership(ANCHOR, f"{KYC_2025}, para 5(iv)(b)"),
]
