"""unsolicited-penalty."""

from __future__ import annotations

from common import ANCHOR, CC_2022, CC_2022_FROM, CC_2025
from rulekit import Rule, Var, at_least, dec


def unsolicited_penalty(effective: str, cite: str) -> Rule:
    """11(4): reverse the charges and pay twice their value."""
    return Rule(
        id="unsolicited-penalty",
        record="CC-06a-iv",
        cite=cite,
        effective=effective,
        inputs=(Var("charges", "amount"),),
        outputs=("penalty", "reversed"),
        readings={
            "twice the charges": lambda x: {
                "penalty": at_least(2 * x["charges"]),
                "reversed": at_least(x["charges"]),
            }
        },
        probes=lambda: [
            {"charges": dec(v)} for v in ("0", "0.01", "1", "499.99", "1250.50")
        ],
    )


VERSIONS = [
    unsolicited_penalty(CC_2022_FROM, f"{CC_2022}, para 6(a)(iv)"),
    unsolicited_penalty(ANCHOR, f"{CC_2025}, para 11(4)"),
]
