from datetime import date, timedelta
from decimal import Decimal

from rulekit import Allowed, Rule, Var, exactly


def between(first, last):
    return Allowed(lambda value: first <= value <= last, f"from {first} to {last}")


def reading(last_day):
    """last_day: from the inputs, the last day on which details are in time."""

    def read(x):
        if x["dues_at_request"] <= 0:
            return {}
        return {
            "details_provided": exactly(True),
            "details_date": between(x["request_date"], last_day(x)),
            "payment_advised": exactly(True),
        }

    return read


def day_of_receipt(x):
    return x["request_date"]


def before_last_day_of_cycle(x):
    # A request received on the last day can still be answered that day.
    return max(x["request_date"], x["billing_cycle_end"] - timedelta(days=1))


def last_day_of_cycle(x):
    return x["billing_cycle_end"]


def valid(x):
    return x["billing_cycle_end"] >= x["request_date"] and x["dues_at_request"] >= 0


def probes():
    request = date(2026, 1, 10)
    return [
        {
            "request_date": request,
            "billing_cycle_end": request + timedelta(days=days),
            "dues_at_request": Decimal(dues),
        }
        for days in (0, 1, 2, 15, 30)
        for dues in ("0", "0.01", "1", "5000")
    ]


VERSIONS: list[Rule] = [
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
            "'upon receipt' means the day the request is received": reading(
                day_of_receipt
            ),
            "any day before the last day of the billing cycle is in time": reading(
                before_last_day_of_cycle
            ),
            "any day up to and including the last day of the cycle is in time": reading(
                last_day_of_cycle
            ),
        },
        probes=probes,
        valid=valid,
        source="primary",
    )
]
