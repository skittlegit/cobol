from rulekit import Rule, Var, at_most

from datetime import date
from decimal import Decimal
from itertools import product


def make_reading(bill_day_counts, same_cycle_only, floor_at_zero):
    def reading(x):
        if x["transaction_paid"]:
            return {}  # Scenario 3: consent is needed before adjusting
        if x["liability_with_business"] and x["timeframe_agreed"]:
            return {}  # paragraph 32: adjusted when the parties agreed
        if x["refund_date"] < x["cycle_start_date"]:
            return {}  # belongs to an earlier bill
        if x["refund_date"] > x["bill_date"]:
            return {}  # Scenario 2: the bill is already out
        if x["refund_date"] == x["bill_date"] and not bill_day_counts:
            return {}
        if same_cycle_only and x["purchase_date"] < x["cycle_start_date"]:
            return {}
        due = x["net_debits"] - x["refund_amount"]
        if floor_at_zero:
            due = max(due, Decimal("0"))
        return {"total_amount_due": at_most(due)}

    return reading


READINGS = {
    f"{bill_day}; {scope}; {excess}": make_reading(counts, same_cycle, floor)
    for (bill_day, counts), (scope, same_cycle), (excess, floor) in product(
        (
            ("a refund on the bill day comes before the bill", True),
            ("a refund on the bill day comes after the bill", False),
        ),
        (
            ("only where purchase and refund fall in the same cycle", True),
            ("any refund received in the cycle before the bill", False),
        ),
        (
            ("a refund above the debits leaves nothing due", True),
            ("a refund above the debits shows as a negative amount due", False),
        ),
    )
}


def probes():
    # The dates of Scenario 1.
    base = {
        "purchase_date": date(2023, 10, 15),
        "refund_date": date(2023, 10, 19),
        "refund_amount": Decimal("1200"),
        "cycle_start_date": date(2023, 10, 1),
        "bill_date": date(2023, 10, 30),
        "net_debits": Decimal("5000"),
        "transaction_paid": False,
        "liability_with_business": False,
        "timeframe_agreed": False,
    }
    out = [base]
    # refund day around the bill day
    for day in (
        date(2023, 10, 15),
        date(2023, 10, 29),
        date(2023, 10, 30),
        date(2023, 10, 31),
        date(2023, 11, 4),
    ):
        out.append({**base, "refund_date": day})
    # purchase day around the start of the cycle
    for day in (date(2023, 9, 20), date(2023, 9, 30), date(2023, 10, 1), date(2023, 10, 2)):
        out.append({**base, "purchase_date": day})
    # refund day around the start of the cycle
    for day in (date(2023, 9, 30), date(2023, 10, 1), date(2023, 10, 2)):
        out.append({**base, "purchase_date": date(2023, 9, 20), "refund_date": day})
    # refund below, equal to and above the debits
    for amount in ("0.01", "4999.99", "5000", "5000.01", "7000"):
        out.append({**base, "refund_amount": Decimal(amount)})
    out.append({**base, "net_debits": Decimal("0")})
    for paid in (True, False):
        for liable in (True, False):
            for agreed in (True, False):
                out.append(
                    {
                        **base,
                        "transaction_paid": paid,
                        "liability_with_business": liable,
                        "timeframe_agreed": agreed,
                    }
                )
    return out


VERSIONS: list[Rule] = [
    Rule(
        id="refund-in-bill",
        record="31#5",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 31, Illustration, Scenario 1 "
            "(with paragraph 32)"
        ),
        effective="2025-11-28",
        inputs=(
            Var("purchase_date", "date"),
            Var("refund_date", "date"),
            Var("refund_amount", "amount"),
            Var("cycle_start_date", "date"),
            Var("bill_date", "date"),
            Var("net_debits", "amount"),
            Var("transaction_paid", "bool"),
            Var("liability_with_business", "bool"),
            Var("timeframe_agreed", "bool"),
        ),
        outputs=("total_amount_due",),
        readings=READINGS,
        probes=probes,
        valid=lambda x: (
            x["purchase_date"] <= x["refund_date"]
            and x["cycle_start_date"] <= x["bill_date"]
            and x["refund_amount"] >= 0
        ),
        source="primary",
        notes=(
            "Only an upper bound: billing less than the debits net of the refund "
            "is kinder to the cardholder."
        ),
    )
]
