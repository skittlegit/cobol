from rulekit import Rule, Var, at_most

from datetime import date, timedelta
from decimal import Decimal

INPUTS = (
    Var("open_end_consumer_plan", "bool"),
    Var("grace_period_applies", "bool"),
    Var("statement_sent_date", "date"),
    Var("payment_received_date", "date"),
    Var("payment_satisfies_grace_terms", "bool"),
)

DAYS = 21


def _reading(early_payment_covered):
    """`early_payment_covered`: whether a payment received before the statement
    was sent is received "within" the days after sending."""

    def reading(x):
        if not (
            x["open_end_consumer_plan"]
            and x["grace_period_applies"]
            and x["payment_satisfies_grace_terms"]
        ):
            return {}
        sent = x["statement_sent_date"]
        received = x["payment_received_date"]
        if received > sent + timedelta(days=DAYS):
            return {}
        if received < sent and not early_payment_covered:
            return {}
        return {"grace_loss_finance_charge": at_most(Decimal("0"))}

    return reading


SENT = date(2027, 3, 1)

BASE = {
    "open_end_consumer_plan": True,
    "grace_period_applies": True,
    "statement_sent_date": SENT,
    "payment_received_date": SENT + timedelta(days=DAYS),
    "payment_satisfies_grace_terms": True,
}


def _probes():
    probes = []
    for open_end in (True, False):
        for grace in (True, False):
            for satisfies in (True, False):
                for day in (-1, 0, 1, 20, 21, 22):
                    probes.append(
                        {
                            **BASE,
                            "open_end_consumer_plan": open_end,
                            "grace_period_applies": grace,
                            "payment_satisfies_grace_terms": satisfies,
                            "payment_received_date": SENT + timedelta(days=day),
                        }
                    )
    return probes


VERSIONS: list[Rule] = [
    Rule(
        id="grace-loss-charge",
        record="1026.5(b)(2)(ii)(B)(1)(ii)#1",
        cite="12 CFR 1026.5(b)(2)(ii)(B)(1)(ii)",
        effective="2026-12-18",
        inputs=INPUTS,
        outputs=("grace_loss_finance_charge",),
        readings={
            "covers_any_receipt_up_to_day_21": _reading(True),
            "covers_only_receipt_from_sending_to_day_21": _reading(False),
        },
        probes=_probes,
        source="primary",
        notes=(
            "'Within 21 days after' sending is counted with the day after sending "
            "as day 1, so day 21 is covered."
        ),
    )
]
