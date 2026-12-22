"""otp-balance-cap."""

from __future__ import annotations

from typing import Any

from common import ANCHOR, KYC_2025, LAKH
from rulekit import ANYTHING, Allowed, Rule, Var, amounts_around, dec, exactly


def otp_balance_cap(effective: str, cite: str) -> Rule:
    """25(3): an account opened with Aadhaar OTP e-KYC: the aggregate
    balance of all the customer's deposit accounts shall not exceed one
    lakh; beyond it the bank ceases operations until CDD is complete."""

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        total = x["savings_balance"] + x["term_balance"]
        if total > LAKH and not x["cdd_done"]:
            return {"ceased": exactly(True)}
        return {"ceased": ANYTHING}

    def probes() -> list[dict[str, Any]]:
        out = []
        for term in (dec(0), dec(40000), dec("99999.99")):
            for savings in amounts_around(LAKH - term, LAKH):
                for cdd in (False, True):
                    out.append(
                        {
                            "savings_balance": savings,
                            "term_balance": term,
                            "cdd_done": cdd,
                        }
                    )
        for term in amounts_around(LAKH):
            out.append(
                {"savings_balance": dec(0), "term_balance": term, "cdd_done": False}
            )
        return out

    return Rule(
        id="otp-balance-cap",
        record="KYC-otp-balance",
        cite=cite,
        effective=effective,
        inputs=(
            Var("savings_balance", "amount"),
            Var("term_balance", "amount"),
            Var("cdd_done", "bool"),
        ),
        outputs=("ceased",),
        readings={"more than one lakh in all": required},
        probes=probes,
        marks={"savings_balance": (LAKH,), "term_balance": (LAKH,)},
        edges=("savings_balance", "term_balance"),
    )


VERSIONS = [otp_balance_cap(ANCHOR, f"{KYC_2025}, para 25(3)")]
