"""dormant-closure."""

from __future__ import annotations

import datetime as dt
from typing import Any

from common import ANCHOR, CC_2022, CC_2022_FROM, CC_2025
from rulekit import (
    COUNTINGS,
    Allowed,
    Rule,
    Var,
    add_months,
    date_pairs,
    dec,
    exactly,
    ints_around,
    passed,
    passed_months,
)


def dormant_closure(effective: str, cite: str) -> Rule:
    """20 (8(b) before): a card unused for more than one year: start closure
    after telling the cardholder; with no reply in 30 days, close it,
    subject to dues.

    The intimation is the first step of closing a dormant card, so only one
    sent once the card was dormant counts. A dormant card is not closed
    without one, nor while the 30 days for a reply run. Closing a card that
    is not dormant is outside this clause, and so is anything after a reply,
    whose content is unknown. The year and the 30 days are separate
    periods, so each may be counted either way (A3)."""

    def required(x: dict[str, Any], year: str, window: str) -> dict[str, Allowed]:
        out: dict[str, Allowed] = {}
        dormant = passed_months(x["last_used"], x["check_date"], 12, year)
        sent = x["check_date"] - dt.timedelta(days=x["days_since_intimation"])
        valid = x["intimated"] and passed_months(x["last_used"], sent, 12, year)
        if dormant and not valid:
            out["intimate"] = exactly(True)
            if not x["reply"]:
                out["close"] = exactly(False)
        elif valid and not x["reply"]:
            if not passed(x["days_since_intimation"], 30, window):
                out["close"] = exactly(False)
            elif x["dues"] == 0:
                out["close"] = exactly(True)
        return out

    def probes() -> list[dict[str, Any]]:
        out = []
        # Intimations sent around the day the card turns dormant.
        for start, _ in date_pairs([0], years=(2027,)):
            anniversary = add_months(start, 12)
            for sent_off in (-1, 0, 1, 2):
                for days in [0, 1, *ints_around(30, low=28)]:
                    out.append(
                        {
                            "last_used": start,
                            "check_date": anniversary
                            + dt.timedelta(days=sent_off + days),
                            "intimated": True,
                            "days_since_intimation": days,
                            "reply": False,
                            "dues": dec(0),
                        }
                    )
        for start, _ in date_pairs([0], years=(2026, 2027)):
            anniversary = add_months(start, 12)
            for off in (-1, 0, 1, 2):
                out.append(
                    {
                        "last_used": start,
                        "check_date": anniversary + dt.timedelta(days=off),
                        "intimated": False,
                        "days_since_intimation": 0,
                        "reply": False,
                        "dues": dec(0),
                    }
                )
        for days in ints_around(30):
            for reply in (False, True):
                for dues in (dec(0), dec("0.01")):
                    out.append(
                        {
                            "last_used": dt.date(2025, 1, 10),
                            "check_date": dt.date(2027, 1, 10),
                            "intimated": True,
                            "days_since_intimation": days,
                            "reply": reply,
                            "dues": dues,
                        }
                    )
        return out

    return Rule(
        id="dormant-closure",
        record="CC-08b",
        cite=cite,
        effective=effective,
        inputs=(
            Var("last_used", "date"),
            Var("check_date", "date"),
            Var("intimated", "bool"),
            Var("days_since_intimation", "int"),
            Var("reply", "bool"),
            Var("dues", "amount"),
        ),
        outputs=("intimate", "close"),
        readings={
            f"year {year}, reply window {window}": (
                lambda x, year=year, window=window: required(x, year, window)
            )
            for year in COUNTINGS
            for window in COUNTINGS
        },
        probes=probes,
        valid=lambda x: (
            x["check_date"] >= x["last_used"]
            and (x["intimated"] or (x["days_since_intimation"] == 0 and not x["reply"]))
        ),
        marks={"days_since_intimation": (30,)},
        provisos={"if no reply": "reply", "subject to dues": "dues"},
        omitted=(
            "the CIC update within 30 days of closure: a second event, after the run",
        ),
    )


VERSIONS = [
    dormant_closure(CC_2022_FROM, f"{CC_2022}, para 8(b)"),
    dormant_closure(ANCHOR, f"{CC_2025}, para 20"),
]
