from rulekit import Allowed, Rule, Var, at_most, exactly

from datetime import date, timedelta
from typing import Any


def _same_day_allowed(x: dict[str, Any]) -> dict[str, Allowed]:
    if not x["fee_assessed"]:
        return {}
    return {"notice_provided": exactly(True), "notice_date": at_most(x["fee_date"])}


def _earlier_day_needed(x: dict[str, Any]) -> dict[str, Allowed]:
    if not x["fee_assessed"]:
        return {}
    return {
        "notice_provided": exactly(True),
        "notice_date": at_most(x["fee_date"] - timedelta(days=1)),
    }


def _probes() -> list[dict[str, Any]]:
    days = (
        date(2027, 3, 15),
        date(2027, 3, 16),
        date(2027, 1, 1),  # the day before is in another year
        date(2028, 2, 29),
        date(2028, 3, 1),  # the day before is 29 February
    )
    return [
        {"fee_assessed": assessed, "fee_date": day}
        for assessed in (True, False)
        for day in days
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="initial-notice-fee-timing",
        record="1026.56(d)(1)(i)#1",
        cite="12 CFR 1026.56(d)(1)(i)",
        effective="2026-12-18",
        inputs=(Var("fee_assessed", "bool"), Var("fee_date", "date")),
        outputs=("notice_provided", "notice_date"),
        readings={
            "notice_may_come_earlier_on_the_day_of_the_fee": _same_day_allowed,
            "notice_must_come_on_a_day_before_the_fee": _earlier_day_needed,
        },
        probes=_probes,
        source="primary",
    )
]
