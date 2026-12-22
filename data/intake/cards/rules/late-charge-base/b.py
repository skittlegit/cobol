from rulekit import Rule, Var, at_most

from decimal import Decimal

ZERO = Decimal("0")


def _outstanding(x):
    left = (
        x["total_amount_due"]
        - x["payments_credited"]
        - x["refunds_credited"]
        - x["reversals_credited"]
    )
    return max(ZERO, left)


def _outstanding_less_taxes(x):
    ceiling = max(ZERO, _outstanding(x) - x["unpaid_taxes_levies_charges"])
    return {"late_charge_base": at_most(ceiling)}


def _case(total, payments, refunds, reversals, taxes):
    return {
        "total_amount_due": Decimal(total),
        "payments_credited": Decimal(payments),
        "refunds_credited": Decimal(refunds),
        "reversals_credited": Decimal(reversals),
        "unpaid_taxes_levies_charges": Decimal(taxes),
    }


def _probes():
    return [
        # Nothing credited, without and with unpaid taxes.
        _case("10000", "0", "0", "0", "0"),
        _case("10000", "0", "0", "0", "0.01"),
        _case("10000", "0", "0", "0", "250"),
        # Each kind of credit alone, then together.
        _case("10000", "4000", "0", "0", "0"),
        _case("10000", "0", "1500", "0", "0"),
        _case("10000", "0", "0", "700", "0"),
        _case("10000", "4000", "0", "0", "250"),
        _case("10000", "0", "1500", "0", "250"),
        _case("10000", "0", "0", "700", "250"),
        _case("10000", "4000", "1500", "700", "0"),
        _case("10000", "4000", "1500", "700", "250"),
        # Only taxes left unpaid, and one paisa more than that.
        _case("10000", "9750", "0", "0", "250"),
        _case("10000", "9749.99", "0", "0", "250"),
        # Just short of cleared, exactly cleared, overpaid.
        _case("10000", "9999.99", "0", "0", "0"),
        _case("10000", "10000", "0", "0", "0"),
        _case("10000", "10000.01", "0", "0", "0"),
        _case("10000", "8000", "1500", "499.99", "0"),
        _case("10000", "8000", "1500", "500", "0"),
        _case("10000", "8000", "1500", "500.01", "0"),
        _case("0", "0", "0", "0", "0"),
    ]


def _valid(x):
    credits_and_taxes = (
        x["payments_credited"],
        x["refunds_credited"],
        x["reversals_credited"],
        x["unpaid_taxes_levies_charges"],
    )
    # Unpaid taxes are part of what is outstanding, so cannot exceed it.
    return (
        all(amount >= 0 for amount in credits_and_taxes)
        and x["unpaid_taxes_levies_charges"] <= _outstanding(x)
    )


VERSIONS: list[Rule] = [
    Rule(
        id="late-charge-base",
        record="23#8",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraphs 23(2), 23(5) and 23(6)"
        ),
        effective="2025-11-28",
        inputs=(
            Var("total_amount_due", "amount"),
            Var("payments_credited", "amount"),
            Var("refunds_credited", "amount"),
            Var("reversals_credited", "amount"),
            Var("unpaid_taxes_levies_charges", "amount"),
        ),
        outputs=("late_charge_base",),
        readings={
            "at most the total due less all credits and less unpaid taxes, levies "
            "and charges": _outstanding_less_taxes,
        },
        probes=_probes,
        valid=_valid,
        notes=(
            "Late payment charges are 'any other charges' within 23(2), so unpaid "
            "taxes, levies and charges come out of the base. A smaller base is "
            "always allowed."
        ),
    )
]
