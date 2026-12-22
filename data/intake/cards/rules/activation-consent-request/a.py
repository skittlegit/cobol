from rulekit import Rule, Var, exactly

from datetime import date, timedelta

LIMIT_DAYS = 30


def _reading(issue_day_counts):
    def read(x):
        days = (x["check_date"] - x["issue_date"]).days
        if issue_day_counts:
            days += 1
        if not x["activated"] and days > LIMIT_DAYS:
            return {"otp_consent_sought": exactly(True)}
        return {}

    return read


def _probes():
    return [
        {
            "issue_date": issued,
            "check_date": issued + timedelta(days=days),
            "activated": activated,
        }
        for issued in (date(2026, 1, 1), date(2026, 2, 10), date(2026, 12, 15))
        for days in (0, 1, 28, 29, 30, 31, 32, 60)
        for activated in (False, True)
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="activation-consent-request",
        record="11#15",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 11(6)"
        ),
        effective="2025-11-28",
        inputs=(
            Var("issue_date", "date"),
            Var("check_date", "date"),
            Var("activated", "bool"),
        ),
        outputs=("otp_consent_sought",),
        readings={
            "the 30 days are counted from the day after issue": _reading(False),
            "the day of issue is the first of the 30 days": _reading(True),
        },
        probes=_probes,
        valid=lambda x: x["check_date"] >= x["issue_date"],
        source="primary",
        notes="The text does not forbid seeking consent earlier than it requires.",
        edges=("issue_date->check_date",),
    )
]
