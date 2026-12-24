"""dormant-closure."""

from __future__ import annotations

import datetime as dt
from typing import Any

from common import ANCHOR, CC_2022, CC_2022_FROM, CC_2025
from rulekit import (
    ANYTHING,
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

    The clause gives the order of the steps and no day for the first or the
    last, so a run that has not told the cardholder yet, or not closed the
    card yet, breaks nothing (A25). A dormant card is not closed without an
    intimation, nor while the 30 days for a reply run. Whether an intimation
    counts that was sent before the card was dormant is a matter of reading
    (A3, A25). Closing a card that is not dormant is outside this clause, and
    so is anything after a reply, whose content is unknown. The year and the
    30 days are separate periods, so each may be counted either way (A3)."""

    def required(
        x: dict[str, Any], year: str, window: str, early: bool
    ) -> dict[str, Allowed]:
        out: dict[str, Allowed] = {"intimate": ANYTHING, "close": ANYTHING}
        dormant = passed_months(x["last_used"], x["check_date"], 12, year)
        sent = x["check_date"] - dt.timedelta(days=x["days_since_intimation"])
        told = x["intimated"] and (
            early or passed_months(x["last_used"], sent, 12, year)
        )
        waited = told and passed(x["days_since_intimation"], 30, window)
        if dormant and not x["reply"] and not waited:
            out["close"] = exactly(False)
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
            f"year {year}, reply window {window}, {when}": (
                lambda x, year=year, window=window, early=early: required(
                    x, year, window, early
                )
            )
            for year in COUNTINGS
            for window in COUNTINGS
            for when, early in (
                ("told once dormant", False),
                ("told at any time before", True),
            )
        },
        probes=probes,
        valid=lambda x: (
            x["check_date"] >= x["last_used"]
            and (x["intimated"] or (x["days_since_intimation"] == 0 and not x["reply"]))
        ),
        marks={"days_since_intimation": (30,)},
        provisos={
            "if no reply": "reply",
            "subject to dues": "omitted: it lifts a duty to close on a given day, "
            "which the clause does not set",
        },
        omitted=(
            (
                "never telling the cardholder of a dormant card, or never closing "
                "it: a breach, but no single run shows it"
            ),
            "the CIC update within 30 days of closure: a second event, after the run",
        ),
    )


VERSIONS = [
    dormant_closure(CC_2022_FROM, f"{CC_2022}, para 8(b)"),
    dormant_closure(ANCHOR, f"{CC_2025}, para 20"),
]
