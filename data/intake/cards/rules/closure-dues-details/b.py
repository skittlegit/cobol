from datetime import date, timedelta
from decimal import Decimal

from rulekit import Rule, Var, at_most, exactly

ONE_DAY = timedelta(days=1)


def _reading(latest_day):
    def reading(x):
        if x["dues_at_request"] <= 0:
            return {}
        return {
            "details_provided": exactly(True),
            "details_date": at_most(latest_day(x)),
            "payment_advised": exactly(True),
        }

    return reading


def _request_day(x):
    return x["request_date"]


def _day_before_cycle_end(x):
    # A request received on the last day can still be answered that day.
    return max(x["request_date"], x["billing_cycle_end"] - ONE_DAY)


def _cycle_end(x):
    return x["billing_cycle_end"]


def probes():
    dues = (Decimal("0"), Decimal("0.01"), Decimal("12500.00"))
    dates = (
        (date(2026, 1, 5), date(2026, 1, 20)),  # mid-cycle
        (date(2026, 1, 18), date(2026, 1, 20)),  # two days left
        (date(2026, 1, 19), date(2026, 1, 20)),  # one day left
        (date(2026, 1, 20), date(2026, 1, 20)),  # last day of the cycle
        (date(2026, 1, 21), date(2026, 2, 20)),  # first day of the next cycle
    )
    return [
        {"request_date": request, "billing_cycle_end": end, "dues_at_request": due}
        for request, end in dates
        for due in dues
    ]


def valid(x):
    return x["billing_cycle_end"] >= x["request_date"] and x["dues_at_request"] >= 0


VERSIONS = [
    Rule(
        id="closure-dues-details",
        record="19#6",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 19, Explanation"
        ),
        effective="2025-11-28",
        inputs=(
            Var("request_date", "date"),
            Var("billing_cycle_end", "date"),
            Var("dues_at_request", "amount"),
        ),
        outputs=("details_provided", "details_date", "payment_advised"),
        readings={
            "upon_receipt_means_the_same_day": _reading(_request_day),
            "before_the_last_day_of_the_cycle": _reading(_day_before_cycle_end),
            "no_later_than_the_last_day_of_the_cycle": _reading(_cycle_end),
        },
        probes=probes,
        valid=valid,
        source="primary",
    )
]
