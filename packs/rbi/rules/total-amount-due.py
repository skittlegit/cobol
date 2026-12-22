"""total-amount-due."""

from __future__ import annotations

from common import ANCHOR, CC_2024, CC_2024_FROM, CC_2025
from rulekit import Rule, Var, at_most, dec


def total_amount_due(effective: str, cite: str) -> Rule:
    """5(21): the Total Amount Due is the statement total net of credits in
    the cycle. Readings: the net figure, or the net figure floored at zero
    when credits exceed debits. A ceiling: a statement asking for less than
    is due is kinder to the cardholder, and the breach is a TAD that ignores
    credits."""
    return Rule(
        id="total-amount-due",
        record="CC-03a-xxi",
        cite=cite,
        effective=effective,
        inputs=(Var("debits", "amount"), Var("credits", "amount")),
        outputs=("tad",),
        readings={
            "net of credits": lambda x: {"tad": at_most(x["debits"] - x["credits"])},
            "net, not below zero": lambda x: {
                "tad": at_most(max(x["debits"] - x["credits"], dec(0)))
            },
        },
        probes=lambda: [
            {"debits": d, "credits": c}
            for d in (dec(0), dec("100.00"), dec("2500.50"))
            for c in (dec(0), dec("99.99"), dec("100.00"), dec("100.01"))
        ],
        provisos={"net of credit received during the billing cycle": "credits"},
    )


VERSIONS = [
    total_amount_due(CC_2024_FROM, f"{CC_2024}, para 3(a)(xxi)"),
    total_amount_due(ANCHOR, f"{CC_2025}, para 5(21)"),
]
