from rulekit import Rule, Var, exactly

from datetime import date, timedelta
from decimal import Decimal

INPUTS = (
    Var("credit_card_account", "bool"),
    Var("open_end_consumer_plan", "bool"),
    Var("home_secured", "bool"),
    Var("statement_sent_date", "date"),
    Var("payment_received_date", "date"),
    Var("payment_amount", "amount"),
    Var("required_minimum_payment", "amount"),
)


def _reading(early_payment_covered):
    """`early_payment_covered`: whether a payment received before the statement
    was sent is received "within" the days after sending."""

    def reading(x):
        if not x["open_end_consumer_plan"]:
            return {}
        if x["payment_amount"] < x["required_minimum_payment"]:
            return {}  # not a required minimum periodic payment
        # (A)(2) gives 21 days; (B)(2)(ii) gives every open-end plan 14.
        card_rule = x["credit_card_account"] and not x["home_secured"]
        days = 21 if card_rule else 14
        sent = x["statement_sent_date"]
        received = x["payment_received_date"]
        if received > sent + timedelta(days=days):
            return {}
        if received < sent and not early_payment_covered:
            return {}
        return {"treated_as_late": exactly(False)}

    return reading


SENT = date(2027, 3, 1)

BASE = {
    "credit_card_account": True,
    "open_end_consumer_plan": True,
    "home_secured": False,
    "statement_sent_date": SENT,
    "payment_received_date": SENT + timedelta(days=21),
    "payment_amount": Decimal("35.00"),
    "required_minimum_payment": Decimal("35.00"),
}


def _probes():
    probes = []
    for card in (True, False):
        for open_end in (True, False):
            for home in (True, False):
                for day in (-1, 0, 1, 13, 14, 15, 20, 21, 22):
                    probes.append(
                        {
                            **BASE,
                            "credit_card_account": card,
                            "open_end_consumer_plan": open_end,
                            "home_secured": home,
                            "payment_received_date": SENT + timedelta(days=day),
                        }
                    )
    for card, day in ((True, 21), (False, 14)):
        for amount in ("34.99", "35.01"):
            probes.append(
                {
                    **BASE,
                    "credit_card_account": card,
                    "payment_received_date": SENT + timedelta(days=day),
                    "payment_amount": Decimal(amount),
                }
            )
    return probes


def _valid(x):
    return x["payment_amount"] > 0 and x["required_minimum_payment"] >= 0


VERSIONS: list[Rule] = [
    Rule(
        id="late-treatment",
        record="1026.5(b)(2)(ii)(A)(2)#1",
        cite="12 CFR 1026.5(b)(2)(ii)(A)(2) and (B)(2)(ii)",
        effective="2026-12-18",
        inputs=INPUTS,
        outputs=("treated_as_late",),
        readings={
            "covers_any_receipt_up_to_last_day": _reading(True),
            "covers_only_receipt_from_sending_to_last_day": _reading(False),
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "'Within N days after' sending is counted with the day after sending "
            "as day 1, so day N is covered. That matches the companion rule that "
            "a statement sent N days before the due date is in time. Payments "
            "later than day N, or below the required minimum, are not constrained."
        ),
    )
]
