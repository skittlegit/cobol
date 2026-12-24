"""cic-update."""

from __future__ import annotations

from typing import Any

from common import ANCHOR, CC_2022, CC_2022_FROM, CC_2025
from rulekit import (
    ANYTHING,
    COUNTINGS,
    Allowed,
    Rule,
    Var,
    exactly,
    ints_around,
    passed,
)


def cic_update(effective: str, cite: str) -> Rule:
    """36 (12(b) before): after settlement, update the CIC within 30 days;
    release information, particularly about the default, only once any dispute
    is settled.

    During a dispute the 30 days may be read to run, since news of the
    settlement is not the default that is held back, or to wait with all other
    information (A25). No action is wrong on both. Before day 30 not having
    sent the update breaks nothing, whatever the program calls it."""

    def required(x: dict[str, Any], c: str, waits: bool) -> dict[str, Allowed]:
        if x["dispute_open"] and waits:
            return {"action": ANYTHING}
        if passed(x["days_since_settlement"], 30, c):
            return {"action": exactly("sla_breached")}
        return {"action": ANYTHING}

    return Rule(
        id="cic-update",
        record="CC-12b",
        cite=cite,
        effective=effective,
        inputs=(Var("days_since_settlement", "int"), Var("dispute_open", "bool")),
        outputs=("action",),
        readings={
            f"{c}, {how}": lambda x, c=c, waits=waits: required(x, c, waits)
            for c in COUNTINGS
            for how, waits in (
                ("the 30 days run during a dispute", False),
                ("everything waits for the dispute", True),
            )
        },
        probes=lambda: [
            {"days_since_settlement": days, "dispute_open": dispute}
            for days in [0, 1, 60] + ints_around(30)
            for dispute in (False, True)
        ],
        marks={"days_since_settlement": (30,)},
        provisos={"only after disputes are settled": "dispute_open"},
        omitted=(
            (
                "disclosing the default itself during a dispute: no output says "
                "that the program did"
            ),
        ),
    )


VERSIONS = [
    cic_update(CC_2022_FROM, f"{CC_2022}, para 12(b)"),
    cic_update(ANCHOR, f"{CC_2025}, para 36"),
]
