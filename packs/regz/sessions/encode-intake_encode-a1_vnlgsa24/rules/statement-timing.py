from rulekit import Allowed, Rule, Var, at_most

from datetime import date, timedelta
from typing import Any


def _latest_sending_day(x: dict[str, Any]) -> dict[str, Allowed]:
    limits: list[date] = []
    if x["open_end_consumer_plan"]:
        # (A)(1): credit card accounts, plan not home-secured.
        if x["credit_card_account"] and not x["home_secured"]:
            limits.append(x["payment_due_date"] - timedelta(days=21))
        # (B)(1)(i): every open-end consumer plan with a grace period.
        if x["grace_period_applies"]:
            limits.append(x["grace_period_expiration_date"] - timedelta(days=21))
        # (B)(2)(i): every open-end consumer plan, grace period or not.
        limits.append(x["late_cutoff_date"] - timedelta(days=14))
    if not limits:
        return {}
    return {"statement_sent_date": at_most(min(limits))}


BASE: dict[str, Any] = {
    "credit_card_account": True,
    "open_end_consumer_plan": True,
    "home_secured": False,
    "payment_due_date": date(2027, 3, 25),
    "grace_period_applies": True,
    "grace_period_expiration_date": date(2027, 3, 25),
    "late_cutoff_date": date(2027, 3, 25),
}


def _case(**changes: Any) -> dict[str, Any]:
    return {**BASE, **changes}


def _probes() -> list[dict[str, Any]]:
    # Which duties apply.
    cases = [
        _case(
            credit_card_account=card,
            open_end_consumer_plan=plan,
            home_secured=home,
            grace_period_applies=grace,
        )
        for card in (True, False)
        for plan in (True, False)
        for home in (True, False)
        for grace in (True, False)
    ]
    # Which duty sets the limit: due date against grace period expiration.
    for day in (24, 25, 26):
        cases.append(_case(grace_period_expiration_date=date(2027, 3, day)))
    # The 14-day duty overtakes a 21-day duty when its date is 7 days earlier.
    for day in (17, 18, 19):
        cutoff = date(2027, 3, day)
        cases += [
            _case(late_cutoff_date=cutoff),
            _case(late_cutoff_date=cutoff, grace_period_applies=False),
            _case(late_cutoff_date=cutoff, credit_card_account=False),
            _case(late_cutoff_date=cutoff, home_secured=True),
        ]
    # Periods running back over the end of a leap February and of a year.
    for day in (date(2028, 3, 10), date(2027, 1, 10)):
        cases.append(
            _case(
                payment_due_date=day,
                grace_period_expiration_date=day,
                late_cutoff_date=day,
            )
        )
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="statement-timing",
        record="1026.5(b)(2)(ii)(A)(1)#1",
        cite="12 CFR 1026.5(b)(2)(ii)(A)(1), (B)(1)(i) and (B)(2)(i)",
        effective="2026-12-18",
        inputs=(
            Var("credit_card_account", "bool"),
            Var("open_end_consumer_plan", "bool"),
            Var("home_secured", "bool"),
            Var("payment_due_date", "date"),
            Var("grace_period_applies", "bool"),
            Var("grace_period_expiration_date", "date"),
            Var("late_cutoff_date", "date"),
        ),
        outputs=("statement_sent_date",),
        readings={"sent_on_or_before_the_date_less_21_or_14_days": _latest_sending_day},
        probes=_probes,
        source="primary",
        notes=(
            "Paragraph (B) covers all accounts under an open-end consumer credit "
            "plan, so credit card accounts must meet (A) and (B) together."
        ),
    )
]
