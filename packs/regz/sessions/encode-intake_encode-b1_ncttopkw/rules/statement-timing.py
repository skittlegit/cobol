from rulekit import Rule, Var, at_most

from datetime import date, timedelta

INPUTS = (
    Var("credit_card_account", "bool"),
    Var("open_end_consumer_plan", "bool"),
    Var("home_secured", "bool"),
    Var("payment_due_date", "date"),
    Var("grace_period_applies", "bool"),
    Var("grace_period_expiration_date", "date"),
    Var("late_cutoff_date", "date"),
)


def _reading(extra_days):
    """`extra_days` is 0 if the day N days before the date is in time, and 1
    if N whole days must lie between the two dates."""

    def reading(x):
        if not x["open_end_consumer_plan"]:
            return {}
        # (B)(2)(i): every open-end plan, with or without a grace period.
        latest = [x["late_cutoff_date"] - timedelta(days=14 + extra_days)]
        # (B)(1)(i): every open-end plan with a grace period.
        if x["grace_period_applies"]:
            latest.append(
                x["grace_period_expiration_date"] - timedelta(days=21 + extra_days)
            )
        # (A)(1): credit card accounts, not home-secured.
        if x["credit_card_account"] and not x["home_secured"]:
            latest.append(x["payment_due_date"] - timedelta(days=21 + extra_days))
        return {"statement_sent_date": at_most(min(latest))}

    return reading


DUE = date(2027, 3, 26)

BASE = {
    "credit_card_account": True,
    "open_end_consumer_plan": True,
    "home_secured": False,
    "payment_due_date": DUE,
    "grace_period_applies": True,
    "grace_period_expiration_date": DUE,
    "late_cutoff_date": DUE,
}


def _probes():
    probes = []
    # Every combination of the conditions on scope.
    for card in (True, False):
        for open_end in (True, False):
            for home in (True, False):
                for grace in (True, False):
                    probes.append(
                        {
                            **BASE,
                            "credit_card_account": card,
                            "open_end_consumer_plan": open_end,
                            "home_secured": home,
                            "grace_period_applies": grace,
                        }
                    )
    # Which of the three limits comes first, around each point where it changes.
    for card in (True, False):
        for shift in (-1, 1):
            probes.append(
                {
                    **BASE,
                    "credit_card_account": card,
                    "grace_period_expiration_date": DUE + timedelta(days=shift),
                }
            )
        for shift in (-8, -7, -6):
            probes.append(
                {
                    **BASE,
                    "credit_card_account": card,
                    "late_cutoff_date": DUE + timedelta(days=shift),
                }
            )
            probes.append(
                {
                    **BASE,
                    "credit_card_account": card,
                    "grace_period_applies": False,
                    "late_cutoff_date": DUE + timedelta(days=shift),
                }
            )
    return probes


VERSIONS: list[Rule] = [
    Rule(
        id="statement-timing",
        record="1026.5(b)(2)(ii)(A)(1)#1",
        cite="12 CFR 1026.5(b)(2)(ii)(A)(1), (B)(1)(i) and (B)(2)(i)",
        effective="2026-12-18",
        inputs=INPUTS,
        outputs=("statement_sent_date",),
        readings={
            "day_exactly_n_days_before_is_in_time": _reading(0),
            "n_whole_days_must_lie_between": _reading(1),
        },
        probes=_probes,
        source="primary",
        notes=(
            "Paragraph (B) covers all accounts under an open-end consumer credit "
            "plan, so credit card accounts are held to it as well as to (A)."
        ),
    )
]
