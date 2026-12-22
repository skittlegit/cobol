"""Whether, and from which day, interest may be levied on a transaction."""

from datetime import date
from decimal import Decimal

from rulekit import ANYTHING, Allowed, Rule, Var, exactly

_AMOUNTS = (
    "total_amount_due",
    "payments_by_due_date",
    "refunds_by_due_date",
    "reversals_by_due_date",
    "previous_bill_balance",
)


def _cleared(x):
    credits = (
        x["payments_by_due_date"]
        + x["refunds_by_due_date"]
        + x["reversals_by_due_date"]
    )
    return credits >= x["total_amount_due"]


def _result(x, interest_free_period_lost):
    if not interest_free_period_lost:
        return {
            "interest_levied": exactly(False),
            "interest_start_date": exactly(None),
        }
    first_day = x["transaction_date"]
    return {
        "interest_levied": ANYTHING,
        "interest_start_date": Allowed(
            lambda value: value is None or value >= first_day,
            f"empty or >= {first_day}",
        ),
    }


def _this_bill_or_previous(x):
    return _result(x, not _cleared(x) or x["previous_bill_balance"] > 0)


def _this_bill_only(x):
    return _result(x, not _cleared(x))


def _valid(x):
    return x["transaction_date"] <= x["payment_due_date"] and all(
        x[name] >= 0 for name in _AMOUNTS
    )


def _probes():
    rows = (
        # total, payments, refunds, reversals, previous bill's balance
        ("10000", "0", "0", "0", "0"),
        ("10000", "500", "0", "0", "0"),
        ("10000", "9999.99", "0", "0", "0"),
        ("10000", "10000", "0", "0", "0"),
        ("10000", "10000.01", "0", "0", "0"),
        ("10000", "8500", "1500", "0", "0"),
        ("10000", "8499.99", "1500", "0", "0"),
        ("10000", "9300", "0", "700", "0"),
        ("10000", "9299.99", "0", "700", "0"),
        ("10000", "7800", "1500", "700", "0"),
        ("10000", "7799.99", "1500", "700", "0"),
        ("10000", "0", "10000", "0", "0"),
        ("10000", "0", "0", "10000", "0"),
        ("10000", "10000", "0", "0", "0.01"),
        ("10000", "10000", "0", "0", "2000"),
        ("10000", "9999.99", "0", "0", "2000"),
        ("0", "0", "0", "0", "0"),
        ("0.01", "0", "0", "0", "0"),
    )
    dates = (
        (date(2026, 1, 10), date(2026, 2, 19)),
        (date(2026, 1, 30), date(2026, 2, 19)),
    )
    return [
        {
            "transaction_date": transaction,
            "payment_due_date": due,
            **dict(zip(_AMOUNTS, map(Decimal, row))),
        }
        for transaction, due in dates
        for row in rows
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="interest-start",
        record="23#18",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 23(6) Explanation, with 23(3) "
            "and 30"
        ),
        effective="2025-11-28",
        inputs=(
            Var("transaction_date", "date"),
            Var("payment_due_date", "date"),
            Var("total_amount_due", "amount"),
            Var("payments_by_due_date", "amount"),
            Var("refunds_by_due_date", "amount"),
            Var("reversals_by_due_date", "amount"),
            Var("previous_bill_balance", "amount"),
        ),
        outputs=("interest_levied", "interest_start_date"),
        readings={
            "the interest-free period is lost if this bill is not cleared by the "
            "due date, or while the previous bill has a balance": (
                _this_bill_or_previous
            ),
            "the interest-free period is lost only if this bill is not cleared by "
            "the due date": _this_bill_only,
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "Refunds and reversals before the due date count towards clearing the "
            "bill: paragraph 30 has them adjusted against the payment due. Interest "
            "'may' be levied, so none, or a later start, is allowed."
        ),
    )
]
