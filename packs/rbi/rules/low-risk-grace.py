"""low-risk-grace."""

from __future__ import annotations

import datetime as dt
from typing import Any

from common import ANCHOR, KYC_2025
from rulekit import (
    ANYTHING,
    COUNTED,
    NOT_COUNTED,
    Allowed,
    Reading,
    Rule,
    Var,
    add_months,
    date_pairs,
    exactly,
)

GRACE_FLOOR = dt.date(2026, 6, 30)


def low_risk_grace(effective: str, cite: str) -> Rule:
    """42(2): a low-risk individual whose KYC has fallen due keeps every
    transaction until one year after it fell due or 30 June 2026,
    whichever is later. Readings: the year's last day allowed, or one day
    shorter (the due date counted). 30 June 2026 is allowed in both."""

    def reading(counting: str) -> Reading:
        def required(x: dict[str, Any]) -> dict[str, Allowed]:
            if x["risk"] != "low" or x["kyc_updated"]:
                return {"transactions_allowed": ANYTHING}
            year_end = add_months(x["kyc_due_date"], 12)
            if counting == COUNTED:
                year_end -= dt.timedelta(days=1)
            floor = GRACE_FLOOR  # "up to" includes the day (GCA s. 9; A19 blind)
            if x["check_date"] <= max(year_end, floor):
                return {"transactions_allowed": exactly(True)}
            return {"transactions_allowed": ANYTHING}

        return required

    def probes() -> list[dict[str, Any]]:
        out = []
        for due, _ in date_pairs([0], years=(2025, 2026, 2027)):
            checks = [
                add_months(due, 12) + dt.timedelta(days=d) for d in (-2, -1, 0, 1, 2)
            ]
            checks += [GRACE_FLOOR + dt.timedelta(days=d) for d in (-1, 0, 1)]
            for on in checks:
                if on < due:
                    continue
                for risk in ("low", "medium"):
                    out.append(
                        {
                            "risk": risk,
                            "kyc_due_date": due,
                            "check_date": on,
                            "kyc_updated": False,
                        }
                    )
        return out

    return Rule(
        id="low-risk-grace",
        record="KYC-low-risk-grace",
        cite=cite,
        effective=effective,
        inputs=(
            Var("risk", "enum", ("low", "medium", "high")),
            Var("kyc_due_date", "date"),
            Var("check_date", "date"),
            Var("kyc_updated", "bool"),
        ),
        outputs=("transactions_allowed",),
        readings={
            "the year's last day allowed": reading(NOT_COUNTED),
            "the year one day shorter": reading(COUNTED),
        },
        provisos={"whichever is later": "kyc_due_date"},
        probes=probes,
        valid=lambda x: x["check_date"] >= x["kyc_due_date"],
        edges=("kyc_due_date->check_date",),
        omitted=(
            "individual customers only: the run is taken to be about one",
            "regular monitoring of these accounts: a process, not an outcome",
        ),
    )


VERSIONS = [low_risk_grace(ANCHOR, f"{KYC_2025}, para 42(2)")]
