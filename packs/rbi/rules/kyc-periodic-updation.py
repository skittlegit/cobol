"""kyc-periodic-updation."""

from __future__ import annotations

from typing import Any

from common import ANCHOR, KYC_2016, KYC_2025
from rulekit import ANYTHING, Allowed, Rule, Var, exactly, ints_around


def kyc_periodic(effective: str, cite: str) -> Rule:
    """42(1) (38 before): periodic updation at least every 2, 8 and 10 years
    for high, medium and low risk. The input is whole years since the last
    updation, so once it reaches the interval the interval has run out:
    updation is due. (A reading "due only once it exceeds the interval"
    would leave a high-risk customer undue at 2 years 11 months; A3 dropped
    it.)"""
    every = {"high": 2, "medium": 8, "low": 10}

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        due = x["years_since_kyc"] >= every[x["risk"]]
        return {"due": exactly(True) if due else ANYTHING}

    return Rule(
        id="kyc-periodic-updation",
        record="KYC-periodic-updation",
        cite=cite,
        effective=effective,
        inputs=(
            Var("risk", "enum", ("high", "medium", "low")),
            Var("years_since_kyc", "int"),
        ),
        outputs=("due",),
        readings={"due at the mark": required},
        probes=lambda: [
            {"risk": risk, "years_since_kyc": years}
            for risk, mark in every.items()
            for years in ints_around(mark)
        ],
        marks={"years_since_kyc": (2, 8, 10)},
    )


VERSIONS = [
    # Earliest pinned text: the 2016 MD consolidated through 2018-07-12.
    kyc_periodic("2018-07-12", f"{KYC_2016}, para 38"),
    kyc_periodic(ANCHOR, f"{KYC_2025}, para 42(1)"),
]
