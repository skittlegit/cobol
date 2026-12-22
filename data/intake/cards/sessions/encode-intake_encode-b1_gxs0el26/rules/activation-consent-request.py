from rulekit import Rule, Var, exactly

from datetime import date, timedelta
from itertools import product


def issue_day_not_counted(x):
    days = (x["check_date"] - x["issue_date"]).days
    if not x["activated"] and days > 30:
        return {"otp_consent_sought": exactly(True)}
    return {}


def issue_day_counted(x):
    days = (x["check_date"] - x["issue_date"]).days + 1
    if not x["activated"] and days > 30:
        return {"otp_consent_sought": exactly(True)}
    return {}


def probes():
    issue_dates = (
        date(2025, 11, 28),
        date(2026, 1, 1),
        date(2026, 1, 31),
        date(2028, 2, 1),
    )
    return [
        {
            "issue_date": issued,
            "check_date": issued + timedelta(days=days),
            "activated": activated,
        }
        for issued, days, activated in product(
            issue_dates, (0, 1, 28, 29, 30, 31, 32, 60), (False, True)
        )
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="activation-consent-request",
        record="11#15",
        cite=(
            "Paragraph 11(6), RBI (Commercial Banks - Credit Cards and Debit Cards: "
            "Issuance and Conduct) Directions, 2025"
        ),
        effective="2025-11-28",
        inputs=(
            Var("issue_date", "date"),
            Var("check_date", "date"),
            Var("activated", "bool"),
        ),
        outputs=("otp_consent_sought",),
        readings={
            "the 30 days start the day after issuance": issue_day_not_counted,
            "the day of issuance is the first of the 30 days": issue_day_counted,
        },
        probes=probes,
        valid=lambda x: x["check_date"] >= x["issue_date"],
        source="primary",
        notes=(
            "The text does not forbid asking for consent earlier, or asking about a "
            "card already activated, so those outcomes are not constrained."
        ),
    )
]
