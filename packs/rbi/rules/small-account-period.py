"""small-account-period."""

from __future__ import annotations

import datetime as dt
from typing import Any

from common import ANCHOR, KYC_2025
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

COVID_FROM, COVID_TO = dt.date(2020, 4, 1), dt.date(2020, 6, 30)


def small_account_period(effective: str, cite: str) -> Rule:
    """28(4)(v), (vii): a small account stays operational for 12 months,
    which the bank may extend by 12 more if the holder has applied for an
    OVD within the first 12; and from 2020-04-01 to 2020-06-30 whatever
    its age."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        o, on = x["opened_date"], x["check_date"]
        # (vii) overrides (v): operational from 2020-04-01 to 2020-06-30. And
        # "shall remain operational initially": not closed in the first 12
        # months (both from the A19 blind encoding).
        if COVID_FROM <= on <= COVID_TO or not passed_months(o, on, 12, c):
            return {"operational": exactly(True)}
        if passed_months(o, on, 24, c):
            return {"operational": exactly(False)}
        if passed_months(o, on, 12, c) and not x["ovd_applied"]:
            return {"operational": exactly(False)}
        return {"operational": ANYTHING}

    return Rule(
        id="small-account-period",
        record="KYC-small-account-period",
        cite=cite,
        effective=effective,
        inputs=(
            Var("opened_date", "date"),
            Var("check_date", "date"),
            Var("ovd_applied", "bool"),
        ),
        outputs=("operational",),
        readings=by_counting(required),
        provisos={"provided the account holder applies": "ovd_applied"},
        probes=lambda: [
            {
                "opened_date": o,
                "check_date": add_months(o, m) + dt.timedelta(days=d),
                "ovd_applied": v,
            }
            for o, _ in date_pairs([0], years=(2026, 2027))
            for m in (12, 24)
            for d in (-2, -1, 0, 1, 2)
            for v in (False, True)
        ],
        valid=lambda x: x["check_date"] >= x["opened_date"],
        edges=("opened_date->check_date",),
        omitted=(
            (
                "28(4)(vii): other periods the Central Government notifies: not "
                "known in advance"
            ),
        ),
    )


VERSIONS = [small_account_period(ANCHOR, f"{KYC_2025}, para 28(4)(v)")]
