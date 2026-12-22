from rulekit import Allowed, Rule, Var, exactly

from datetime import date, timedelta
from decimal import Decimal
from typing import Any


def _protected(x: dict[str, Any]) -> dict[str, Allowed]:
    if not x["open_end_consumer_plan"]:
        return {}
    # (A)(2) gives 21 days; (B)(2)(ii) gives every open-end consumer plan 14.
    days = 21 if x["credit_card_account"] and not x["home_secured"] else 14
    elapsed = (x["payment_received_date"] - x["statement_sent_date"]).days
    pays_minimum = x["payment_amount"] >= x["required_minimum_payment"]
    if pays_minimum and 0 <= elapsed <= days:
        return {"treated_as_late": exactly(False)}
    return {}


SENT = date(2027, 3, 1)

BASE: dict[str, Any] = {
    "credit_card_account": True,
    "open_end_consumer_plan": True,
    "home_secured": False,
    "statement_sent_date": SENT,
    "payment_received_date": SENT + timedelta(days=21),
    "payment_amount": Decimal("35.00"),
    "required_minimum_payment": Decimal("35.00"),
}


def _case(**changes: Any) -> dict[str, Any]:
    return {**BASE, **changes}


def _probes() -> list[dict[str, Any]]:
    cases = [
        _case(
            credit_card_account=card,
            open_end_consumer_plan=plan,
            home_secured=home,
            payment_received_date=SENT + timedelta(days=days),
        )
        for card in (True, False)
        for plan in (True, False)
        for home in (True, False)
        for days in (13, 14, 15, 20, 21, 22)
    ]
    cases += [
        _case(payment_received_date=SENT + timedelta(days=days)) for days in (-1, 0, 1)
    ]
    for days in (14, 21):
        for amount in ("34.99", "35.00", "35.01"):
            cases.append(
                _case(
                    credit_card_account=days == 21,
                    payment_received_date=SENT + timedelta(days=days),
                    payment_amount=Decimal(amount),
                )
            )
    # A period running over the end of a leap February.
    leap = date(2028, 2, 20)
    cases += [
        _case(
            statement_sent_date=leap,
            payment_received_date=leap + timedelta(days=days),
        )
        for days in (21, 22)
    ]
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="late-treatment",
        record="1026.5(b)(2)(ii)(A)(2)#1",
        cite="12 CFR 1026.5(b)(2)(ii)(A)(2) and (B)(2)(ii)",
        effective="2026-12-18",
        inputs=(
            Var("credit_card_account", "bool"),
            Var("open_end_consumer_plan", "bool"),
            Var("home_secured", "bool"),
            Var("statement_sent_date", "date"),
            Var("payment_received_date", "date"),
            Var("payment_amount", "amount"),
            Var("required_minimum_payment", "amount"),
        ),
        outputs=("treated_as_late",),
        readings={"day_after_sending_is_day_1_and_last_day_is_included": _protected},
        probes=_probes,
        source="primary",
        notes=(
            "The day of sending is not counted: that is the plain sense of 'days "
            "after', and it matches the companion duty to send the statement at "
            "least 21 (or 14) days before the due date."
        ),
    )
]
