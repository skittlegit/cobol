"""stale-instrument."""

from __future__ import annotations

import datetime as dt
from typing import Any

from common import ANCHOR, KYC_2016, KYC_2025
from rulekit import (
    ANYTHING,
    Allowed,
    Rule,
    Var,
    add_months,
    by_counting,
    date_pairs,
    exactly,
    passed_months,
)


def stale_instrument(effective: str, cite: str) -> Rule:
    """67 (59 of the 2016 MD): no payment of a cheque, draft, pay order or
    banker's cheque presented beyond three months from its date. A month is
    a calendar month (General Clauses Act, s. 3(35)); readings: whether
    the day three months on is still inside the period."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        if passed_months(x["instrument_date"], x["presented_date"], 3, c):
            return {"pay": exactly(False)}
        return {"pay": ANYTHING}

    def probes() -> list[dict[str, Any]]:
        out = []
        for start, _ in date_pairs([0], years=(2026, 2027)):
            end = add_months(start, 3)
            for d in (-2, -1, 0, 1, 2, 30):
                out.append(
                    {
                        "instrument_date": start,
                        "presented_date": end + dt.timedelta(days=d),
                    }
                )
            out.append({"instrument_date": start, "presented_date": start})
        return out

    return Rule(
        id="stale-instrument",
        edges=("instrument_date->presented_date",),
        record="KYC-stale-instrument",
        cite=cite,
        effective=effective,
        inputs=(Var("instrument_date", "date"), Var("presented_date", "date")),
        outputs=("pay",),
        readings=by_counting(required),
        probes=probes,
        valid=lambda x: x["presented_date"] >= x["instrument_date"],
        omitted=(
            (
                "the kind of instrument: all four kinds are treated alike, so the run "
                "need not say which"
            ),
        ),
    )


VERSIONS = [
    stale_instrument("2018-07-12", f"{KYC_2016}, para 59"),
    stale_instrument(ANCHOR, f"{KYC_2025}, para 67"),
]
