from rulekit import Rule, Var, at_most

from datetime import date, timedelta

DEFAULT_DAYS = 7
PROVISIONS = ("paragraph_65_clause_10", "rule_9_1c")


def _reading(notified_replaces_seven, first_day_counts):
    def read(x):
        if not x["info_is_additional_or_updated"]:
            return {}
        if x["obtained_under"] not in PROVISIONS:
            return {}
        notified = x.get("notified_period_days")
        if notified is None:
            days = DEFAULT_DAYS
        elif notified_replaces_seven:
            days = notified
        else:
            days = max(DEFAULT_DAYS, notified)
        if first_day_counts:
            days -= 1
        return {
            "info_furnished_date": at_most(x["info_obtained_date"] + timedelta(days=days))
        }

    return read


def _valid(x):
    notified = x.get("notified_period_days")
    return notified is None or notified >= 1


def _probes():
    return [
        {
            "info_is_additional_or_updated": new_info,
            "obtained_under": provision,
            "info_obtained_date": obtained,
            "notified_period_days": notified,
        }
        for new_info in (True, False)
        for provision in PROVISIONS + ("other",)
        for obtained in (date(2025, 12, 1), date(2025, 12, 28), date(2026, 2, 24))
        for notified in (1, 3, 6, 7, 8, 10, 30)
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="ckycr-furnish-update",
        record="65#14",
        cite=(
            "RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
            "paragraph 65(8), second sentence"
        ),
        effective="2025-11-28",
        inputs=(
            Var("info_is_additional_or_updated", "bool"),
            Var(
                "obtained_under",
                "enum",
                ("paragraph_65_clause_10", "rule_9_1c", "other"),
            ),
            Var("info_obtained_date", "date"),
            Var("notified_period_days", "int"),
        ),
        outputs=("info_furnished_date",),
        readings={
            "a notified period replaces the seven days; "
            "days counted from the day after the information is obtained": _reading(
                notified_replaces_seven=True, first_day_counts=False
            ),
            "a notified period replaces the seven days; "
            "the day the information is obtained is the first day": _reading(
                notified_replaces_seven=True, first_day_counts=True
            ),
            "the bank may keep to either the seven days or the notified period; "
            "days counted from the day after the information is obtained": _reading(
                notified_replaces_seven=False, first_day_counts=False
            ),
            "the bank may keep to either the seven days or the notified period; "
            "the day the information is obtained is the first day": _reading(
                notified_replaces_seven=False, first_day_counts=True
            ),
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "Information that is neither additional nor updated, or that was obtained "
            "under another provision, is outside the sentence and left unconstrained."
        ),
    )
]
