"""refund-cutoff."""

from __future__ import annotations

from typing import Any

from common import ANCHOR, CC_2022, CC_2022_FROM, CC_2024, CC_2024_FROM, CC_2025
from rulekit import ANYTHING, Allowed, Rule, Var, around, dec, exactly


def refund_cutoff(effective: str, cite: str) -> Rule:
    """31 (10(h); 10(f) as issued): explicit consent to adjust a credit
    beyond the lower of 1% of the limit and Rs 5000."""

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        cutoff = min(x["credit_limit"] * dec("0.01"), dec(5000))
        if x["refund"] > cutoff:
            return {"consent_required": exactly(True)}
        return {"consent_required": ANYTHING}

    def probes() -> list[dict[str, Any]]:
        out = []
        for limit in (
            "0",
            "1000",
            "99999.99",
            "100000",
            "499999.99",
            "500000",
            "500000.01",
            "1000000",
        ):
            cutoff = min(dec(limit) * dec("0.01"), dec(5000)).quantize(dec("0.01"))
            for refund in around([cutoff], dec("0.01")):
                out.append({"credit_limit": dec(limit), "refund": refund})
        return out

    return Rule(
        id="refund-cutoff",
        record="CC-10h",
        cite=cite,
        effective=effective,
        inputs=(Var("credit_limit", "amount"), Var("refund", "amount")),
        outputs=("consent_required",),
        readings={"beyond the lower cut-off": required},
        probes=probes,
        marks={"refund": (dec(5000),), "credit_limit": (dec(500000),)},
        provisos={"whichever is lower": "credit_limit"},
        omitted=(
            (
                "consent sought within 7 days and reversal within 3 working days: "
                "service windows on later events, not what one run decides"
            ),
        ),
    )


VERSIONS = [
    refund_cutoff(CC_2022_FROM, f"{CC_2022}, para 10(f)"),
    refund_cutoff(CC_2024_FROM, f"{CC_2024}, para 10(h)"),
    refund_cutoff(ANCHOR, f"{CC_2025}, para 31"),
]
