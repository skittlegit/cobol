"""ckycr-upload."""

from __future__ import annotations

import datetime as dt
from typing import Any

from common import ANCHOR, KYC_2025
from rulekit import (
    ANYTHING,
    Allowed,
    Rule,
    Var,
    by_counting,
    date_pairs,
    exactly,
    passed,
)


def ckycr_upload(effective: str, cite: str) -> Rule:
    """65(2) (56(b) of the 2016 MD, undated there): capture a new customer's
    KYC records and upload them to the CKYCR within 10 days of the
    account-based relationship starting. The sibling of 65(8)."""

    start = dt.date.fromisoformat(effective)

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        # A relationship begun before the text took effect may be outside
        # it (A17 blind encoding): such accounts are not judged.
        days = (x["check_date"] - x["opened_date"]).days
        if x["opened_date"] >= start and not x["uploaded"] and passed(days, 10, c):
            return {"overdue": exactly(True)}
        return {"overdue": ANYTHING}

    return Rule(
        id="ckycr-upload",
        edges=("opened_date->check_date",),
        record="KYC-ckycr-upload",
        cite=cite,
        effective=effective,
        inputs=(
            Var("opened_date", "date"),
            Var("check_date", "date"),
            Var("uploaded", "bool"),
        ),
        outputs=("overdue",),
        readings=by_counting(required),
        probes=lambda: [
            {"opened_date": a, "check_date": b, "uploaded": u}
            for a, b in date_pairs((0, 8, 9, 10, 11, 12, 40), years=(2027,))
            for u in (False, True)
        ],
        valid=lambda x: x["check_date"] >= x["opened_date"],
        omitted=(
            "capture in the CERSAI templates (65(4)): form, not a date the run sees",
        ),
    )


# A17. 65(2) is also 56(b) of the 2016 MD's last consolidation, with no
# footnote dating it; the 2018 text has no deadline. Only the 2025
# text dates it.
VERSIONS = [ckycr_upload(ANCHOR, f"{KYC_2025}, para 65(2)")]
