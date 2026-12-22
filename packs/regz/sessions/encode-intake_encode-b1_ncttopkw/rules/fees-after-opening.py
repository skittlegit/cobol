from rulekit import Rule, Var, at_most

from datetime import date, timedelta
from decimal import Decimal

FEE_TYPES = (
    "annual",
    "application",
    "balance_transfer",
    "cash_advance",
    "late_payment",
    "over_the_limit",
    "returned_payment",
    "other",
)

EXEMPT_TYPES = ("late_payment", "over_the_limit", "returned_payment")

INPUTS = (
    Var("credit_card_account", "bool"),
    Var("open_end_consumer_plan", "bool"),
    Var("home_secured", "bool"),
    Var("account_opening_date", "date"),
    Var("first_usable_date", "date"),
    Var("credit_limit_at_opening", "amount"),
    Var("fee_date", "date"),
    Var("fee_type", "enum", FEE_TYPES),
    Var("consumer_required_to_pay", "bool"),
    Var("earlier_fees_total", "amount"),
)

SHARE = Decimal("0.25")


def _anniversary(day):
    try:
        return day.replace(year=day.year + 1)
    except ValueError:  # 29 February
        return date(day.year + 1, 3, 1)


def _reading(anniversary_included):
    def reading(x):
        if (
            not x["credit_card_account"]
            or not x["open_end_consumer_plan"]
            or x["home_secured"]
        ):
            return {}
        if x["fee_type"] in EXEMPT_TYPES or not x["consumer_required_to_pay"]:
            return {}
        # Open no earlier than the first day the account can be used.
        opened = max(x["account_opening_date"], x["first_usable_date"])
        last_day = _anniversary(opened)
        if not anniversary_included:
            last_day -= timedelta(days=1)
        if not opened <= x["fee_date"] <= last_day:
            return {}
        room = SHARE * x["credit_limit_at_opening"] - x["earlier_fees_total"]
        return {"fee_charged": at_most(max(Decimal("0"), room))}

    return reading


OPENED = date(2027, 1, 15)

BASE = {
    "credit_card_account": True,
    "open_end_consumer_plan": True,
    "home_secured": False,
    "account_opening_date": OPENED,
    "first_usable_date": OPENED,
    "credit_limit_at_opening": Decimal("500.00"),
    "fee_date": date(2027, 6, 1),
    "fee_type": "annual",
    "consumer_required_to_pay": True,
    "earlier_fees_total": Decimal("0.00"),
}


def _probes():
    changes = [
        {},
        {"credit_card_account": False},
        {"open_end_consumer_plan": False},
        {"home_secured": True},
    ]
    # Fee type, and whether the consumer must pay it.
    for fee_type in FEE_TYPES:
        for required in (True, False):
            changes.append(
                {"fee_type": fee_type, "consumer_required_to_pay": required}
            )
    # Room left under the 25 percent limit (125.00 here).
    for earlier in ("100.00", "124.99", "125.00", "125.01", "200.00"):
        changes.append({"earlier_fees_total": Decimal(earlier)})
    # Limits that change the ceiling, one with a fraction of a cent in it.
    for limit in ("0.00", "499.99", "500.01", "333.35"):
        changes.append({"credit_limit_at_opening": Decimal(limit)})
    # Start and end of the first year.
    for fee_date in (
        date(2027, 1, 14),
        date(2027, 1, 15),
        date(2027, 1, 16),
        date(2028, 1, 14),
        date(2028, 1, 15),
        date(2028, 1, 16),
    ):
        changes.append({"fee_date": fee_date})
    # Usable later than the recorded opening: the year starts and ends later.
    for fee_date in (
        date(2027, 1, 15),
        date(2027, 1, 31),
        date(2027, 2, 1),
        date(2028, 1, 15),
        date(2028, 1, 16),
        date(2028, 1, 31),
        date(2028, 2, 1),
        date(2028, 2, 2),
    ):
        changes.append(
            {"first_usable_date": date(2027, 2, 1), "fee_date": fee_date}
        )
    # Usable earlier than the recorded opening.
    for fee_date in (
        date(2027, 1, 14),
        date(2027, 1, 15),
        date(2028, 1, 14),
        date(2028, 1, 15),
        date(2028, 1, 16),
    ):
        changes.append(
            {"first_usable_date": date(2027, 1, 10), "fee_date": fee_date}
        )
    # Opened on 29 February.
    for fee_date in (date(2029, 2, 28), date(2029, 3, 1), date(2029, 3, 2)):
        changes.append(
            {
                "account_opening_date": date(2028, 2, 29),
                "first_usable_date": date(2028, 2, 29),
                "fee_date": fee_date,
            }
        )
    return [{**BASE, **change} for change in changes]


def _valid(x):
    return x["credit_limit_at_opening"] >= 0 and x["earlier_fees_total"] >= 0


VERSIONS: list[Rule] = [
    Rule(
        id="fees-after-opening",
        record="1026.52(a)(1)#1",
        cite="12 CFR 1026.52(a)(1) and (a)(2)",
        effective="2026-12-18",
        inputs=INPUTS,
        outputs=("fee_charged",),
        readings={
            "first_year_ends_day_before_anniversary": _reading(False),
            "first_year_includes_anniversary": _reading(True),
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "The 25 percent ceiling is not rounded: a fee rounded up past it "
            "exceeds it. Fees charged before the account is considered open are "
            "not 'during the first year after account opening' and are left "
            "unconstrained."
        ),
    )
]
