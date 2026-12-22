"""otp-credit-cap."""

from __future__ import annotations

from typing import Any

from common import ANCHOR, KYC_2025, LAKH
from rulekit import ANYTHING, CENT, Allowed, Rule, Var, amounts_around, dec, exactly


def otp_credit_cap(effective: str, cite: str) -> Rule:
    """25(4): the same accounts: credits in a financial year, all deposit
    accounts together, shall not exceed two lakh. The program decides
    whether to accept one more credit."""
    cap = 2 * LAKH

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        if x["fy_credits"] + x["credit"] > cap:
            return {"accepted": exactly(False)}
        return {"accepted": ANYTHING}

    return Rule(
        id="otp-credit-cap",
        record="KYC-otp-credits",
        cite=cite,
        effective=effective,
        inputs=(Var("fy_credits", "amount"), Var("credit", "amount")),
        outputs=("accepted",),
        readings={"more than two lakh in the year": required},
        probes=lambda: [
            {"fy_credits": f, "credit": c}
            for c in (CENT, dec(1), dec(5000), dec(150000))
            for f in amounts_around(cap - c, cap)
        ],
        valid=lambda x: x["credit"] > 0,
        marks={"fy_credits": (cap,)},
        edges=("fy_credits",),
        omitted=(
            "the financial year itself: the run is given the year's credits so far",
        ),
    )


VERSIONS = [otp_credit_cap(ANCHOR, f"{KYC_2025}, para 25(4)")]
