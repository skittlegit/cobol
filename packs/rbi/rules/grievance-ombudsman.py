"""grievance-ombudsman."""

from __future__ import annotations

from typing import Any

from common import ANCHOR, CC_2022, CC_2022_FROM, CC_2024, CC_2024_FROM, CC_2025
from rulekit import (
    ANYTHING,
    COUNTINGS,
    Allowed,
    Rule,
    Var,
    date_pairs,
    exactly,
    passed,
    passed_months,
)


def grievance(effective: str, cite: str, period: str) -> Rule:
    """85 (26(c) before): with no satisfactory response within 30 days of
    lodging a complaint ("one month" until 2024-03-07), the complainant may
    go to the RBI Ombudsman. "One month" is read as a calendar month or as 30
    days, each with both countings."""

    def required(x: dict[str, Any], c: str, unit: str) -> dict[str, Allowed]:
        if unit == "30 days":
            due = passed((x["check_date"] - x["complaint_date"]).days, 30, c)
        else:
            due = passed_months(x["complaint_date"], x["check_date"], 1, c)
        return {"eligible": exactly(True) if due else ANYTHING}

    units = ("30 days",) if period == "30 days" else ("calendar month", "30 days")
    readings = {
        f"{unit}, {c}": (lambda x, c=c, unit=unit: required(x, c, unit))
        for unit in units
        for c in COUNTINGS
    }

    return Rule(
        id="grievance-ombudsman",
        record="CC-26c",
        cite=cite,
        effective=effective,
        inputs=(Var("complaint_date", "date"), Var("check_date", "date")),
        outputs=("eligible",),
        readings=readings,
        probes=lambda: [
            {"complaint_date": a, "check_date": b}
            for a, b in date_pairs((0, 27, 28, 29, 30, 31, 32))
        ],
        valid=lambda x: x["check_date"] >= x["complaint_date"],
        notes="No satisfactory response is taken as given: eligibility is the "
        "output, the response is not an input.",
    )


VERSIONS = [
    grievance(CC_2022_FROM, f"{CC_2022}, para 26(c)", period="one month"),
    grievance(CC_2024_FROM, f"{CC_2024}, para 26(c)", period="30 days"),
    grievance(ANCHOR, f"{CC_2025}, para 85", period="30 days"),
]
