"""The amount on which late payment and related charges may be levied."""

from decimal import Decimal

from rulekit import Rule, Var, at_most

_NAMES = (
    "total_amount_due",
    "payments_credited",
    "refunds_credited",
    "reversals_credited",
    "unpaid_taxes_levies_charges",
)


def _outstanding(x):
    left = (
        x["total_amount_due"]
        - x["payments_credited"]
        - x["refunds_credited"]
        - x["reversals_credited"]
    )
    return max(Decimal("0"), left)


def _reading(x):
    ceiling = _outstanding(x) - x["unpaid_taxes_levies_charges"]
    return {"late_charge_base": at_most(max(Decimal("0"), ceiling))}


def _valid(x):
    # The unpaid taxes, levies and charges are part of what is outstanding.
    return (
        all(x[name] >= 0 for name in _NAMES)
        and x["unpaid_taxes_levies_charges"] <= _outstanding(x)
    )


def _probes():
    rows = (
        # total, payments, refunds, reversals, unpaid taxes/levies/charges
        ("10000", "0", "0", "0", "0"),
        ("10000", "0", "0", "0", "0.01"),
        ("10000", "0", "0", "0", "250"),
        ("10000", "0.01", "0", "0", "0"),
        ("10000", "4000", "0", "0", "0"),
        ("10000", "4000", "0", "0", "250"),
        ("10000", "0", "1500", "0", "0"),
        ("10000", "0", "0", "700", "0"),
        ("10000", "4000", "1500", "700", "0"),
        ("10000", "4000", "1500", "700", "250"),
        ("10000", "9750", "0", "0", "250"),
        ("10000", "9749.99", "0", "0", "250"),
        ("10000", "9999.99", "0", "0", "0"),
        ("10000", "9999.99", "0", "0", "0.01"),
        ("10000", "10000", "0", "0", "0"),
        ("10000", "10000.01", "0", "0", "0"),
        ("10000", "8000", "1500", "500", "0"),
        ("10000", "8000", "1500", "499.99", "0"),
        ("10000", "10000", "1500", "0", "0"),
        ("0", "0", "0", "0", "0"),
    )
    return [dict(zip(_NAMES, map(Decimal, row))) for row in rows]


VERSIONS: list[Rule] = [
    Rule(
        id="late-charge-base",
        record="23#8",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 23(2), 23(5) and 23(6) Explanation"
        ),
        effective="2025-11-28",
        inputs=tuple(Var(name, "amount") for name in _NAMES),
        outputs=("late_charge_base",),
        readings={
            "outstanding amount net of all credits, without unpaid taxes, levies "
            "and charges": _reading,
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "Late payment charges are among the 'any other charges' that 23(2) "
            "bars on unpaid taxes/levies/charges. A smaller base is allowed."
        ),
    )
]
