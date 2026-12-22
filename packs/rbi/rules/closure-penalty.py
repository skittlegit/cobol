"""closure-penalty."""

from __future__ import annotations

from typing import Any

from common import ANCHOR, CC_2022, CC_2022_FROM, CC_2024, CC_2024_FROM, CC_2025
from rulekit import ANYTHING, Allowed, Rule, Var, at_least, dec, weekend_layout


def least_calendar_delay(elapsed: int, weekend: int, holiday: int) -> int:
    """The fewest calendar days after the seventh working day, of ``elapsed``
    days holding ``weekend`` weekend days and ``holiday`` other holidays:
    every starting weekday that fits the counts is tried, and the holidays
    take the earliest weekdays, which puts the seventh working day as late as
    it can be."""
    delays = []
    for start in range(7):
        flags = weekend_layout(start, elapsed)
        if sum(flags) != weekend:
            continue
        working = [i + 1 for i, off in enumerate(flags) if not off][holiday:]
        delays.append(elapsed - working[6] if len(working) >= 7 else 0)
    return min(delays, default=0)


def closure_penalty(effective: str, cite: str, per: str) -> Rule:
    """19 (8(a) before): close within seven working days, subject to dues;
    after that Rs 500 per day of delay (per calendar day from 2024-03-07)
    until closure, provided nothing is outstanding.

    The inputs give day counts, not dates, so the deadline's calendar day is
    not known. The clause sets a floor (the bank may pay more), so each
    reading asks for the least delay the counts allow: in working days,
    working days - 7; in calendar days, the fewest calendar days after the
    seventh working day over every weekday the period can start on, with
    the holidays as early as they can fall (A3). The 2022 "per day" has both
    readings; "per calendar day" from 2024-03-07 has one."""

    def required(x: dict[str, Any], unit: str) -> dict[str, Allowed]:
        if x["outstanding"] > 0:
            return {"penalty": ANYTHING}
        if unit == "working":
            working = x["elapsed_days"] - x["weekend_days"] - x["holiday_days"]
            delay = max(working - 7, 0)
        else:
            delay = least_calendar_delay(
                x["elapsed_days"], x["weekend_days"], x["holiday_days"]
            )
        return {"penalty": at_least(500 * dec(delay)) if delay else ANYTHING}

    def probes() -> list[dict[str, Any]]:
        out = []
        for elapsed in range(5, 25):
            for weekend in sorted(
                {sum(weekend_layout(start, elapsed)) for start in range(7)}
            ):
                for holiday in (0, 1, 2):
                    if not 5 <= elapsed - weekend - holiday <= 12:
                        continue
                    for outstanding in (dec(0), dec("0.01"), dec("2500.00")):
                        out.append(
                            {
                                "elapsed_days": elapsed,
                                "weekend_days": weekend,
                                "holiday_days": holiday,
                                "outstanding": outstanding,
                            }
                        )
        return out

    calendar = {"per calendar day": lambda x: required(x, "calendar")}
    readings = (
        calendar
        if per == "calendar"
        else {**calendar, "per working day": lambda x: required(x, "working")}
    )
    return Rule(
        id="closure-penalty",
        record="CC-08a",
        cite=cite,
        effective=effective,
        inputs=(
            Var("elapsed_days", "int"),
            Var("weekend_days", "int"),
            Var("holiday_days", "int"),
            Var("outstanding", "amount"),
        ),
        outputs=("penalty",),
        readings=readings,
        probes=probes,
        valid=lambda x: (
            x["weekend_days"] + x["holiday_days"] <= x["elapsed_days"]
            and any(
                sum(weekend_layout(start, x["elapsed_days"])) == x["weekend_days"]
                for start in range(7)
            )
        ),
        marks={"elapsed_days": (7,)},
        provisos={
            "subject to dues": "outstanding",
            "provided no outstanding": "outstanding",
        },
    )


VERSIONS = [
    closure_penalty(CC_2022_FROM, f"{CC_2022}, para 8(a)", per="day"),
    closure_penalty(CC_2024_FROM, f"{CC_2024}, para 8(a)", per="calendar"),
    closure_penalty(ANCHOR, f"{CC_2025}, para 19", per="calendar"),
]
