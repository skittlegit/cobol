from rulekit import Allowed, Rule, Var, at_most

from datetime import date, timedelta
from typing import Any

STATED_DAYS = 7
COVERED = ("paragraph_65_clause_10", "rule_9_1c")


def _reading(notified_replaces: bool, first_day_counts: bool):
    def reading(x: dict[str, Any]) -> dict[str, Allowed]:
        if not x["info_is_additional_or_updated"]:
            return {}
        if x["obtained_under"] not in COVERED:
            return {}
        notified = x.get("notified_period_days")
        if notified is None:
            days = STATED_DAYS
        elif notified_replaces:
            days = notified
        else:
            days = max(STATED_DAYS, notified)
        if first_day_counts:
            days -= 1
        due = x["info_obtained_date"] + timedelta(days=days)
        return {"info_furnished_date": at_most(due)}

    return reading


def _valid(x: dict[str, Any]) -> bool:
    notified = x.get("notified_period_days")
    return notified is None or notified >= 1


def _probes() -> list[dict[str, Any]]:
    cases = []
    for obtained in (date(2025, 11, 28), date(2025, 12, 29), date(2026, 2, 24)):
        for updated in (True, False):
            for provision in (*COVERED, "other"):
                for notified in (1, 3, 6, 7, 8, 15, 30):
                    cases.append({
                        "info_is_additional_or_updated": updated,
                        "obtained_under": provision,
                        "info_obtained_date": obtained,
                        "notified_period_days": notified,
                    })
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="ckycr-furnish-update",
        record="65#14",
        cite="RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
             "paragraph 65(8), second sentence",
        effective="2025-11-28",
        inputs=(
            Var("info_is_additional_or_updated", "bool"),
            Var("obtained_under", "enum",
                ("paragraph_65_clause_10", "rule_9_1c", "other")),
            Var("info_obtained_date", "date"),
            Var("notified_period_days", "int"),
        ),
        outputs=("info_furnished_date",),
        readings={
            "a notified period replaces the seven days; days start the day "
            "after the information is obtained": _reading(True, False),
            "a notified period replaces the seven days; the day the "
            "information is obtained is the first day": _reading(True, True),
            "the bank may use the seven days or the notified period, whichever "
            "is longer; days start the day after the information is obtained":
                _reading(False, False),
            "the bank may use the seven days or the notified period, whichever "
            "is longer; the day the information is obtained is the first day":
                _reading(False, True),
        },
        probes=_probes,
        valid=_valid,
        source="primary",
    )
]
