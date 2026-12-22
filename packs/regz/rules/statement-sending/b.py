from rulekit import Rule, Var, exactly

from decimal import Decimal

INPUTS = (
    Var("cycle_end_balance", "amount"),
    Var("finance_charge_imposed", "bool"),
    Var("deemed_uncollectible", "bool"),
    Var("collection_proceedings_instituted", "bool"),
    Var("charged_off", "bool"),
    Var("further_charges_planned", "bool"),
    Var("sending_violates_federal_law", "bool"),
)

THRESHOLD = Decimal("1")


def _required(x):
    return abs(x["cycle_end_balance"]) > THRESHOLD or x["finance_charge_imposed"]


def _excused(x):
    return (
        x["deemed_uncollectible"]
        or x["collection_proceedings_instituted"]
        or (x["charged_off"] and not x["further_charges_planned"])
        or x["sending_violates_federal_law"]
    )


def _statement_due_unless_excused(x):
    # "Need not be sent" excuses the statement; it does not forbid it.
    if _required(x) and not _excused(x):
        return {"statement_sent": exactly(True)}
    return {}


BASE = {
    "cycle_end_balance": Decimal("250.00"),
    "finance_charge_imposed": False,
    "deemed_uncollectible": False,
    "collection_proceedings_instituted": False,
    "charged_off": False,
    "further_charges_planned": False,
    "sending_violates_federal_law": False,
}


def _probes():
    changes = [{}]
    for balance in ("1.01", "1.00", "0.99", "0.00", "-0.99", "-1.00", "-1.01"):
        for charge in (False, True):
            changes.append(
                {
                    "cycle_end_balance": Decimal(balance),
                    "finance_charge_imposed": charge,
                }
            )
    changes += [
        {"deemed_uncollectible": True},
        {"collection_proceedings_instituted": True},
        {"charged_off": True, "further_charges_planned": False},
        {"charged_off": True, "further_charges_planned": True},
        {"charged_off": False, "further_charges_planned": True},
        {"sending_violates_federal_law": True},
        {
            "cycle_end_balance": Decimal("0.00"),
            "finance_charge_imposed": True,
            "deemed_uncollectible": True,
        },
        {
            "cycle_end_balance": Decimal("0.00"),
            "finance_charge_imposed": True,
            "charged_off": True,
            "further_charges_planned": True,
        },
    ]
    return [{**BASE, **change} for change in changes]


VERSIONS: list[Rule] = [
    Rule(
        id="statement-sending",
        record="1026.5(b)(2)(i)#1",
        cite="12 CFR 1026.5(b)(2)(i)",
        effective="2026-12-18",
        inputs=INPUTS,
        outputs=("statement_sent",),
        readings={
            "debit_or_credit_over_1_or_finance_charge": _statement_due_unless_excused,
        },
        probes=_probes,
        source="primary",
        notes=(
            "The excuses only lift the duty to send. Where sending would violate "
            "Federal law, that other law forbids it, not this paragraph."
        ),
    )
]
