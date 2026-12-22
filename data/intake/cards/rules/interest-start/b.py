from rulekit import ANYTHING, Allowed, Rule, Var, exactly

from datetime import date
from decimal import Decimal


def _cleared(x):
    """Whether the total amount due was cleared by the payment due date.
    Refunds and reversals count: paragraph 30 adjusts them against the
    payment due."""
    credited = (
        x["payments_by_due_date"]
        + x["refunds_by_due_date"]
        + x["reversals_by_due_date"]
    )
    return credited >= x["total_amount_due"]


def _no_interest():
    return {"interest_levied": exactly(False), "interest_start_date": exactly(None)}


def _interest_from_transaction(x):
    first = x["transaction_date"]
    return {
        "interest_levied": ANYTHING,
        "interest_start_date": Allowed(
            lambda value: value is None or value >= first, f"empty or >= {first}"
        ),
    }


def _previous_balance_suspends(x):
    if _cleared(x) and x["previous_bill_balance"] <= 0:
        return _no_interest()
    return _interest_from_transaction(x)


def _this_statement_only(x):
    if _cleared(x):
        return _no_interest()
    return _interest_from_transaction(x)


def _case(
    payments,
    refunds="0",
    reversals="0",
    previous="0",
    total="10000",
    transaction=date(2026, 1, 5),
    due=date(2026, 2, 18),
):
    return {
        "transaction_date": transaction,
        "payment_due_date": due,
        "total_amount_due": Decimal(total),
        "payments_by_due_date": Decimal(payments),
        "refunds_by_due_date": Decimal(refunds),
        "reversals_by_due_date": Decimal(reversals),
        "previous_bill_balance": Decimal(previous),
    }


def _probes():
    cases = []
    for previous in ("0", "0.01", "2000"):
        cases += [
            # Payments alone: none, partial, just short, exact, over.
            _case("0", previous=previous),
            _case("500", previous=previous),
            _case("9999.99", previous=previous),
            _case("10000", previous=previous),
            _case("10000.01", previous=previous),
            # Cleared, or just not, only with the help of refunds or reversals.
            _case("9000", refunds="999.99", previous=previous),
            _case("9000", refunds="1000", previous=previous),
            _case("9000", reversals="999.99", previous=previous),
            _case("9000", reversals="1000", previous=previous),
            _case("8000", "1500", "499.99", previous=previous),
            _case("8000", "1500", "500", previous=previous),
            _case("0", refunds="10000", previous=previous),
            _case("0", reversals="10000", previous=previous),
            # Nothing was due.
            _case("0", total="0", previous=previous),
        ]
    # A transaction on the last day of a month, short of and at full payment.
    for payments in ("9999.99", "10000"):
        cases.append(
            _case(payments, transaction=date(2026, 1, 31), due=date(2026, 2, 20))
        )
    return cases


def _valid(x):
    amounts = (
        x["payments_by_due_date"],
        x["refunds_by_due_date"],
        x["reversals_by_due_date"],
        x["previous_bill_balance"],
    )
    # The statement that includes the transaction falls due after it.
    return (
        all(amount >= 0 for amount in amounts)
        and x["transaction_date"] <= x["payment_due_date"]
    )


VERSIONS: list[Rule] = [
    Rule(
        id="interest-start",
        record="23#18",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 23(6), Explanation, read with "
            "paragraphs 23(3) and 30"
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
            "an unpaid balance of the previous bill also suspends the interest-free "
            "period": _previous_balance_suspends,
            "only failing to clear this statement loses the interest-free "
            "period": _this_statement_only,
        },
        probes=_probes,
        valid=_valid,
        omitted=("Amount on which interest is levied: encoded in interest-base.",),
        notes=(
            "Interest 'may' be levied, so levying none, or from a later day, is "
            "always allowed. The second reading takes paragraph 23(3) as a "
            "disclosure duty that gives no separate ground for interest."
        ),
    )
]
