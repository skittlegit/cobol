"""ckycr-update."""

from __future__ import annotations

from typing import Any

from common import ANCHOR, KYC_2016, KYC_2025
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


def ckycr_update(effective: str, cite: str, deadline: bool) -> Rule:
    """65(8) (56(h) as amended 2024-11-06): upload updated KYC information
    to the CKYCR within seven days of receiving it. Before the amendment
    there was no deadline, so that version requires nothing."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        days = (x["check_date"] - x["received_date"]).days
        if deadline and not x["uploaded"] and passed(days, 7, c):
            return {"overdue": exactly(True)}
        return {"overdue": ANYTHING}

    return Rule(
        id="ckycr-update",
        record="KYC-ckycr-update",
        cite=cite,
        effective=effective,
        inputs=(
            Var("received_date", "date"),
            Var("check_date", "date"),
            Var("uploaded", "bool"),
        ),
        outputs=("overdue",),
        readings=by_counting(required) if deadline else {"no deadline": lambda x: {}},
        probes=lambda: [
            {"received_date": a, "check_date": b, "uploaded": u}
            for a, b in date_pairs((0, 5, 6, 7, 8, 9, 30), years=(2027,))
            for u in (False, True)
        ],
        valid=lambda x: x["check_date"] >= x["received_date"],
        omitted=(
            (
                "another period notified by the Central Government: none was found "
                "(A24), and the Gazette was not searched"
            ),
            "an upload that came late: no input gives its day",
        ),
    )


VERSIONS = [
    ckycr_update("2018-07-12", f"{KYC_2016}, para 56(h)", deadline=False),
    ckycr_update(
        "2024-11-06",
        f"{KYC_2016} as amended 2024-11-06, para 56(h)",
        deadline=True,
    ),
    ckycr_update(ANCHOR, f"{KYC_2025}, para 65(8)", deadline=True),
]
