"""otp-one-year."""

from __future__ import annotations

import datetime as dt
from typing import Any

from common import ANCHOR, KYC_2025
from rulekit import (
    Allowed,
    Rule,
    Var,
    add_months,
    by_counting,
    date_pairs,
    exactly,
    passed_months,
)


def otp_one_year(effective: str, cite: str) -> Rule:
    """25(6), 25(7): an OTP e-KYC account may not operate for more than one
    year without identification; past it a deposit account is closed and a
    borrowal account allows no further debits."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        if x["cdd_done"] or not passed_months(x["opened_date"], x["check_date"], 12, c):
            return {}
        if x["account"] == "deposit":
            return {"close": exactly(True)}
        return {"debits_allowed": exactly(False)}

    return Rule(
        id="otp-one-year",
        record="KYC-otp-one-year",
        cite=cite,
        effective=effective,
        inputs=(
            Var("account", "enum", ("deposit", "borrowal")),
            Var("opened_date", "date"),
            Var("check_date", "date"),
            Var("cdd_done", "bool"),
        ),
        outputs=("close", "debits_allowed"),
        readings=by_counting(required),
        provisos={"unless it carries out identification": "cdd_done"},
        probes=lambda: [
            {
                "account": a,
                "opened_date": o,
                "check_date": add_months(o, 12) + d,
                "cdd_done": cdd,
            }
            for a in ("deposit", "borrowal")
            for o, _ in date_pairs([0], years=(2026, 2027))
            for d in (dt.timedelta(days=k) for k in (-2, -1, 0, 1, 2, 40))
            for cdd in (False, True)
        ],
        valid=lambda x: x["check_date"] >= x["opened_date"],
        edges=("opened_date->check_date",),
        omitted=(
            (
                "fresh Aadhaar OTP authentication when paragraphs 26 and 27 are used: "
                "how identification is done, folded into cdd_done"
            ),
        ),
    )


VERSIONS = [otp_one_year(ANCHOR, f"{KYC_2025}, para 25(6)")]
