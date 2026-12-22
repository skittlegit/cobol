"""sanctions-screening."""

from __future__ import annotations

from typing import Any

from common import ANCHOR, KYC_2025
from rulekit import ANYTHING, Allowed, Rule, Var, exactly

UNSC_LISTS = ("UNSC-ISIL-Daesh-AlQaida-1267-1989-2253", "UNSC-Taliban-1988")


def sanctions_screening(effective: str, cite: str) -> Rule:
    """56: no account for anyone on the two UNSC lists. Refusing others
    (on other lists) is the bank's own choice."""

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        if x["listed_on"] in UNSC_LISTS:
            return {"blocked": exactly(True)}
        return {"blocked": ANYTHING}

    values = UNSC_LISTS + ("other-list", "none")
    return Rule(
        id="sanctions-screening",
        record="KYC-unsc-screening",
        cite=cite,
        effective=effective,
        inputs=(Var("listed_on", "enum", values),),
        outputs=("blocked",),
        readings={"both UNSC lists": required},
        probes=lambda: [{"listed_on": v} for v in values],
    )


VERSIONS = [sanctions_screening(ANCHOR, f"{KYC_2025}, para 56")]
