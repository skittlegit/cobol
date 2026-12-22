from rulekit import Rule, Var, at_most

from datetime import date
from decimal import Decimal


def _reading(bill_day_counts, earlier_purchases, paid_too):
    def reading(x):
        # Paragraph 32: the time for adjusting refunds is then as agreed.
        if x["liability_with_business"] and x["timeframe_agreed"]:
            return {}
        refund, bill = x["refund_date"], x["bill_date"]
        before_bill = refund < bill or (bill_day_counts and refund == bill)
        if refund < x["cycle_start_date"] or not before_bill:
            return {}
        same_cycle = x["purchase_date"] >= x["cycle_start_date"]
        if x["transaction_paid"]:
            # A paid purchase of an earlier cycle is Scenario 3: consent first.
            if not (paid_too and same_cycle):
                return {}
        elif not (same_cycle or earlier_purchases):
            return {}
        due = max(x["net_debits"] - x["refund_amount"], Decimal("0"))
        return {"total_amount_due": at_most(due)}

    return reading


def _readings():
    readings = {}
    for bill_day_counts, bill_day in (
        (True, "a refund on the bill date comes before the bill"),
        (False, "a refund on the bill date may come after the bill"),
    ):
        for earlier_purchases, purchase in (
            (False, "only purchases of the same billing cycle"),
            (True, "also unpaid purchases of earlier billing cycles"),
        ):
            for paid_too, paid in (
                (True, "whether or not the purchase was already paid for"),
                (False, "only if the purchase was not already paid for"),
            ):
                readings[f"{bill_day}; {purchase}; {paid}"] = _reading(
                    bill_day_counts, earlier_purchases, paid_too
                )
    return readings


def _probes():
    def case(
        purchase=date(2026, 10, 15),
        refund=date(2026, 10, 19),
        amount="2000",
        net="10000",
        paid=False,
        business=False,
        agreed=False,
    ):
        return {
            "purchase_date": purchase,
            "refund_date": refund,
            "refund_amount": Decimal(amount),
            "cycle_start_date": date(2026, 10, 1),
            "bill_date": date(2026, 10, 30),
            "net_debits": Decimal(net),
            "transaction_paid": paid,
            "liability_with_business": business,
            "timeframe_agreed": agreed,
        }

    cases = [
        case(),
        case(paid=True),
        # the refund against the bill date
        case(refund=date(2026, 10, 29)),
        case(refund=date(2026, 10, 30)),
        case(refund=date(2026, 10, 31)),
        case(refund=date(2026, 10, 30), paid=True),
        # the purchase, then the refund, against the start of the cycle
        case(purchase=date(2026, 9, 30)),
        case(purchase=date(2026, 9, 30), paid=True),
        case(purchase=date(2026, 10, 1)),
        case(purchase=date(2026, 10, 1), refund=date(2026, 10, 1)),
        case(purchase=date(2026, 9, 20), refund=date(2026, 9, 30)),
        case(purchase=date(2026, 9, 20), refund=date(2026, 10, 1)),
        # the refund against the debits
        case(amount="9999.99"),
        case(amount="10000"),
        case(amount="10000.01"),
        case(amount="2000", net="0"),
        # paragraph 32 needs both full liability and an agreement
        case(business=True, agreed=True),
        case(business=True, agreed=False),
        case(business=False, agreed=True),
    ]
    return cases


def _valid(x):
    return (
        x["refund_amount"] > 0
        and x["purchase_date"] <= x["refund_date"]
        and x["cycle_start_date"] <= x["bill_date"]
    )


VERSIONS: list[Rule] = [
    Rule(
        id="refund-in-bill",
        record="31#5",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 31, Scenario 1 (with paragraph 32)"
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
        readings=_readings(),
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "A lower Total Amount Due favours the cardholder and is allowed. Where "
            "the refund exceeds the debits, nothing may be due; the text does not "
            "say whether the balance is shown as zero or as a credit, so both pass."
        ),
    )
]
