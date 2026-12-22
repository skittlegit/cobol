from rulekit import Allowed, Rule, Var, at_most

from datetime import date, timedelta
from decimal import Decimal
from typing import Any


def _no_charge(x: dict[str, Any]) -> dict[str, Allowed]:
    elapsed = (x["payment_received_date"] - x["statement_sent_date"]).days
    if (
        x["open_end_consumer_plan"]
        and x["grace_period_applies"]
        and x["payment_satisfies_grace_terms"]
        and 0 <= elapsed <= 21
    ):
        return {"grace_loss_finance_charge": at_most(Decimal("0"))}
    return {}


SENT = date(2027, 3, 1)

BASE: dict[str, Any] = {
    "open_end_consumer_plan": True,
    "grace_period_applies": True,
    "statement_sent_date": SENT,
    "payment_received_date": SENT + timedelta(days=21),
    "payment_satisfies_grace_terms": True,
}


def _case(**changes: Any) -> dict[str, Any]:
    return {**BASE, **changes}


def _probes() -> list[dict[str, Any]]:
    cases = [
        _case(payment_received_date=SENT + timedelta(days=days))
        for days in (-1, 0, 1, 20, 21, 22)
    ]
    for days in (21, 22):
        received = SENT + timedelta(days=days)
        cases += [
            _case(payment_received_date=received, open_end_consumer_plan=False),
            _case(payment_received_date=received, grace_period_applies=False),
            _case(payment_received_date=received, payment_satisfies_grace_terms=False),
        ]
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
        id="grace-loss-charge",
        record="1026.5(b)(2)(ii)(B)(1)(ii)#1",
        cite="12 CFR 1026.5(b)(2)(ii)(B)(1)(ii)",
        effective="2026-12-18",
        inputs=(
            Var("open_end_consumer_plan", "bool"),
            Var("grace_period_applies", "bool"),
            Var("statement_sent_date", "date"),
            Var("payment_received_date", "date"),
            Var("payment_satisfies_grace_terms", "bool"),
        ),
        outputs=("grace_loss_finance_charge",),
        readings={"day_after_sending_is_day_1_and_day_21_is_included": _no_charge},
        probes=_probes,
        source="primary",
    )
]
