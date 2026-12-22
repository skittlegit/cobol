from rulekit import Allowed, Rule, Var, exactly

from decimal import Decimal
from typing import Any

ONE_DOLLAR = Decimal("1")


def _required(x: dict[str, Any]) -> dict[str, Allowed]:
    called_for = abs(x["cycle_end_balance"]) > ONE_DOLLAR or x["finance_charge_imposed"]
    excused = (
        x["deemed_uncollectible"]
        or x["collection_proceedings_instituted"]
        or (x["charged_off"] and not x["further_charges_planned"])
        or x["sending_violates_federal_law"]
    )
    if called_for and not excused:
        return {"statement_sent": exactly(True)}
    # "Need not be sent" is a permission, so sending anyway is not constrained.
    return {}


BASE: dict[str, Any] = {
    "cycle_end_balance": Decimal("250.00"),
    "finance_charge_imposed": False,
    "deemed_uncollectible": False,
    "collection_proceedings_instituted": False,
    "charged_off": False,
    "further_charges_planned": False,
    "sending_violates_federal_law": False,
}


def _case(**changes: Any) -> dict[str, Any]:
    return {**BASE, **changes}


def _probes() -> list[dict[str, Any]]:
    cases = [
        _case(cycle_end_balance=Decimal(balance), finance_charge_imposed=charge)
        for balance in ("0.00", "0.99", "1.00", "1.01", "-0.99", "-1.00", "-1.01", "250.00")
        for charge in (False, True)
    ]
    for charge in (False, True):
        balance = Decimal("0.00") if charge else Decimal("250.00")
        common = {"cycle_end_balance": balance, "finance_charge_imposed": charge}
        cases += [
            _case(**common, deemed_uncollectible=True),
            _case(**common, collection_proceedings_instituted=True),
            _case(**common, charged_off=True, further_charges_planned=False),
            _case(**common, charged_off=True, further_charges_planned=True),
            _case(**common, charged_off=False, further_charges_planned=True),
            _case(**common, sending_violates_federal_law=True),
        ]
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="statement-sending",
        record="1026.5(b)(2)(i)#1",
        cite="12 CFR 1026.5(b)(2)(i)",
        effective="2026-12-18",
        inputs=(
            Var("cycle_end_balance", "amount"),
            Var("finance_charge_imposed", "bool"),
            Var("deemed_uncollectible", "bool"),
            Var("collection_proceedings_instituted", "bool"),
            Var("charged_off", "bool"),
            Var("further_charges_planned", "bool"),
            Var("sending_violates_federal_law", "bool"),
        ),
        outputs=("statement_sent",),
        readings={"over_one_dollar_either_way_or_finance_charge": _required},
        probes=_probes,
        source="primary",
    )
]
