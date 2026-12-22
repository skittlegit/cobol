"""cic-update."""

from __future__ import annotations

from typing import Any

from common import ANCHOR, CC_2022, CC_2022_FROM, CC_2025
from rulekit import (
    Allowed,
    Rule,
    Var,
    by_counting,
    exactly,
    ints_around,
    one_of,
    passed,
)


def cic_update(effective: str, cite: str) -> Rule:
    """36 (12(b) before): after settlement, update the CIC within 30 days;
    disclose a default only once any dispute is settled."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        if x["dispute_open"]:
            return {"action": exactly("hold")}
        if passed(x["days_since_settlement"], 30, c):
            return {"action": exactly("sla_breached")}
        return {"action": one_of("within_sla", "sla_breached")}

    return Rule(
        id="cic-update",
        record="CC-12b",
        cite=cite,
        effective=effective,
        inputs=(Var("days_since_settlement", "int"), Var("dispute_open", "bool")),
        outputs=("action",),
        readings=by_counting(required),
        probes=lambda: [
            {"days_since_settlement": days, "dispute_open": dispute}
            for days in [0, 1, 60] + ints_around(30)
            for dispute in (False, True)
        ],
        marks={"days_since_settlement": (30,)},
        provisos={"only after disputes are settled": "dispute_open"},
    )


VERSIONS = [
    cic_update(CC_2022_FROM, f"{CC_2022}, para 12(b)"),
    cic_update(ANCHOR, f"{CC_2025}, para 36"),
]
