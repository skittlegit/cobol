from rulekit import Allowed, Reading, Rule, Var, at_most

from collections.abc import Callable
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

ZERO = Decimal("0")
SHARE_OF_LIMIT = Decimal("0.25")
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


def _anniversary(opened: date) -> date:
    """The same day a year later; 1 March for an account opened on 29 February."""
    try:
        return opened.replace(year=opened.year + 1)
    except ValueError:
        return date(opened.year + 1, 3, 1)


def _day_before_anniversary(opened: date) -> date:
    return _anniversary(opened) - timedelta(days=1)


def _day_before_anniversary_feb_28(opened: date) -> date:
    if (opened.month, opened.day) == (2, 29):
        return date(opened.year + 1, 2, 27)
    return _day_before_anniversary(opened)


def _reading(last_day: Callable[[date], date]) -> Reading:
    def read(x: dict[str, Any]) -> dict[str, Allowed]:
        covered_account = (
            x["credit_card_account"]
            and x["open_end_consumer_plan"]
            and not x["home_secured"]
        )
        counted_fee = (
            x["consumer_required_to_pay"] and x["fee_type"] not in EXEMPT_TYPES
        )
        # Open no earlier than the day the consumer may first use the account.
        opened = max(x["account_opening_date"], x["first_usable_date"])
        in_first_year = opened <= x["fee_date"] <= last_day(opened)
        if not (covered_account and counted_fee and in_first_year):
            return {}
        room = SHARE_OF_LIMIT * x["credit_limit_at_opening"] - x["earlier_fees_total"]
        return {"fee_charged": at_most(max(ZERO, room))}

    return read


BASE: dict[str, Any] = {
    "credit_card_account": True,
    "open_end_consumer_plan": True,
    "home_secured": False,
    "account_opening_date": date(2027, 1, 4),
    "first_usable_date": date(2027, 1, 15),
    "credit_limit_at_opening": Decimal("500.00"),
    "fee_date": date(2027, 6, 1),
    "fee_type": "annual",
    "consumer_required_to_pay": True,
    "earlier_fees_total": Decimal("100.00"),
}


def _case(**changes: Any) -> dict[str, Any]:
    return {**BASE, **changes}


def _probes() -> list[dict[str, Any]]:
    cases = [_case()]
    cases += [_case(fee_type=fee_type) for fee_type in FEE_TYPES]
    cases += [
        _case(credit_card_account=False),
        _case(open_end_consumer_plan=False),
        _case(home_secured=True),
        _case(consumer_required_to_pay=False),
    ]
    # Room left under 25 percent of the limit.
    cases += [
        _case(earlier_fees_total=Decimal(total))
        for total in ("0.00", "124.99", "125.00", "125.01", "200.00")
    ]
    cases += [
        _case(credit_limit_at_opening=Decimal(limit), earlier_fees_total=ZERO)
        for limit in ("333.33", "499.99", "500.00", "500.01")
    ]
    # Start and end of the first year, run from the first usable day.
    cases += [
        _case(fee_date=day)
        for day in (
            date(2027, 1, 4),
            date(2027, 1, 14),
            date(2027, 1, 15),
            date(2027, 1, 16),
            date(2028, 1, 3),
            date(2028, 1, 4),
            date(2028, 1, 5),
            date(2028, 1, 14),
            date(2028, 1, 15),
            date(2028, 1, 16),
        )
    ]
    # Usable on the day of opening.
    cases += [
        _case(first_usable_date=date(2027, 1, 4), fee_date=day)
        for day in (
            date(2027, 1, 3),
            date(2027, 1, 4),
            date(2028, 1, 3),
            date(2028, 1, 4),
            date(2028, 1, 5),
        )
    ]
    # Opened on 29 February.
    leap = date(2028, 2, 29)
    cases += [
        _case(account_opening_date=leap, first_usable_date=leap, fee_date=day)
        for day in (
            leap,
            date(2029, 2, 27),
            date(2029, 2, 28),
            date(2029, 3, 1),
            date(2029, 3, 2),
        )
    ]
    return cases


def _valid(x: dict[str, Any]) -> bool:
    return x["credit_limit_at_opening"] >= 0 and x["earlier_fees_total"] >= 0


VERSIONS: list[Rule] = [
    Rule(
        id="fees-after-opening",
        record="1026.52(a)(1)#1",
        cite="12 CFR 1026.52(a)(1) and (a)(2)",
        effective="2026-12-18",
        inputs=(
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
        ),
        outputs=("fee_charged",),
        readings={
            "first_year_ends_the_day_before_the_anniversary": _reading(
                _day_before_anniversary
            ),
            "first_year_includes_the_anniversary": _reading(_anniversary),
            "first_year_ends_before_anniversary_with_feb_29_kept_on_feb_28": _reading(
                _day_before_anniversary_feb_28
            ),
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "Fees charged before the account counts as open are not charged 'during "
            "the first year after account opening' and are left unconstrained. The "
            "25 percent is not rounded: a total above the exact figure exceeds it."
        ),
    )
]
