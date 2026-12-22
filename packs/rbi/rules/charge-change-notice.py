"""charge-change-notice."""

from __future__ import annotations

import datetime as dt
from typing import Any

from common import ANCHOR, CC_2022, CC_2022_FROM, CC_2024, CC_2024_FROM, CC_2025
from rulekit import (
    ANYTHING,
    Allowed,
    Reading,
    Rule,
    Var,
    add_months,
    date_pairs,
    exactly,
)


def charge_change_notice(effective: str, cite: str) -> Rule:
    """23(7) (9(b)(vii), 9(b)(vi) as issued): a change in charges only with
    prospective effect and at least one month's notice. The change is taken
    to be to the cardholder's disadvantage (a binding says so); readings:
    a calendar month, or 30 days."""

    def earliest(x: dict[str, Any], month: str) -> dt.date:
        notice_end = (
            add_months(x["notice_date"], 1)
            if month == "calendar"
            else x["notice_date"] + dt.timedelta(days=30)
        )
        return max(x["change_date"], notice_end)

    def reading(month: str) -> Reading:
        def required(x: dict[str, Any]) -> dict[str, Allowed]:
            if x["txn_date"] < earliest(x, month):
                return {"new_charge": exactly(False)}
            return {"new_charge": ANYTHING}

        return required

    def probes() -> list[dict[str, Any]]:
        out = []
        for notice, _ in date_pairs([0], years=(2027,)):
            for gap in (27, 28, 29, 30, 31, 32, 45):
                change = notice + dt.timedelta(days=gap)
                for txn_off in (-1, 0, 1, 2, 4):
                    out.append(
                        {
                            "notice_date": notice,
                            "change_date": change,
                            "txn_date": change + dt.timedelta(days=txn_off),
                        }
                    )
        return out

    return Rule(
        id="charge-change-notice",
        record="CC-09b-vii",
        cite=cite,
        effective=effective,
        inputs=(
            Var("notice_date", "date"),
            Var("change_date", "date"),
            Var("txn_date", "date"),
        ),
        outputs=("new_charge",),
        readings={"a calendar month": reading("calendar"), "30 days": reading("30")},
        provisos={"prospective effect only": "txn_date"},
        probes=probes,
        valid=lambda x: x["change_date"] >= x["notice_date"],
        omitted=(
            (
                "free closure for a cardholder who leaves over the change: a separate "
                "event the run does not see"
            ),
        ),
    )


VERSIONS = [
    charge_change_notice(CC_2022_FROM, f"{CC_2022}, para 9(b)(vi)"),
    charge_change_notice(CC_2024_FROM, f"{CC_2024}, para 9(b)(vii)"),
    charge_change_notice(ANCHOR, f"{CC_2025}, para 23(7)"),
]
