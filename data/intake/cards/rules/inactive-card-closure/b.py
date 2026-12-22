from datetime import date, timedelta
from decimal import Decimal

from rulekit import Rule, Var, exactly

MUST_CLOSE = {"account_closed": exactly(True)}
MUST_NOT_CLOSE = {"account_closed": exactly(False)}


def _anniversary(day, leap_day_to_march=False):
    try:
        return day.replace(year=day.year + 1)
    except ValueError:  # 29 February
        if leap_day_to_march:
            return date(day.year + 1, 3, 1)
        return date(day.year + 1, 2, 28)


def _past_anniversary(last_use, on):
    return on > _anniversary(last_use)


def _past_anniversary_leap_day_to_march(last_use, on):
    return on > _anniversary(last_use, leap_day_to_march=True)


def _on_or_past_anniversary(last_use, on):
    return on >= _anniversary(last_use)


def _more_than_365_days(last_use, on):
    return (on - last_use).days > 365


def _reading(
    intimation_day_counts=False,
    unused_at_intimation=True,
    only_then=False,
    over_a_year=_past_anniversary,
):
    """intimation_day_counts: the day of intimation is day 1 of the 30 days;
        otherwise the day after it is.
    unused_at_intimation: the year without use must have passed when the
        cardholder is intimated; otherwise by the as-of date.
    only_then: the account may be closed only where the paragraph says it shall
        be. Otherwise the text is silent on closing a card used within the year,
        or after a reply (which may ask for closure), or with dues unpaid.
    over_a_year: how "more than one year" is counted."""

    to_last_day = timedelta(days=29 if intimation_day_counts else 30)
    no_duty = MUST_NOT_CLOSE if only_then else {}

    def reading(x):
        last_use = x["last_use_date"]
        intimated = x["intimation_date"]
        as_of = x["as_of_date"]
        if intimated is not None and intimated > as_of:
            intimated = None  # not intimated yet

        measured_on = as_of
        if unused_at_intimation and intimated is not None:
            measured_on = intimated
        if not over_a_year(last_use, measured_on):
            return no_duty
        if intimated is None:
            return MUST_NOT_CLOSE  # the process starts only after intimation
        if last_use > intimated:
            return no_duty  # used again since that intimation

        last_day = intimated + to_last_day
        replied = x["reply_date"] if x["reply_received"] else None
        if replied is not None and replied <= last_day:
            return no_duty
        if as_of <= last_day:
            return MUST_NOT_CLOSE  # the cardholder still has time to reply
        if x["outstanding_dues"] > 0:
            return no_duty
        return MUST_CLOSE

    return reading


def _case(last_use, intimated, as_of, replied=None, dues="0"):
    """Every date input must hold a date, so an intimation or reply that has not
    happened by the as-of date (None here) is given the day after it."""
    not_yet = as_of + timedelta(days=1)
    return {
        "last_use_date": last_use,
        "intimation_date": not_yet if intimated is None else intimated,
        "reply_received": replied is not None,
        "reply_date": not_yet if replied is None else replied,
        "outstanding_dues": Decimal(dues),
        "as_of_date": as_of,
    }


def probes():
    def after(day, days):
        return day + timedelta(days=days)

    used = date(2025, 12, 1)
    told = date(2026, 12, 10)
    cases = []

    # the 30 days, with and without dues
    for days in (0, 1, 28, 29, 30, 31, 32, 60):
        for dues in ("0", "0.01", "5000.00"):
            cases.append(_case(used, told, after(told, days), dues=dues))

    # a reply around the end of the 30 days
    for reply_days in (0, 10, 28, 29, 30, 31, 32):
        for days in (29, 30, 31, 32, 60):
            if reply_days <= days:
                cases.append(
                    _case(used, told, after(told, days), after(told, reply_days))
                )
    cases.append(_case(used, told, after(told, 40), after(told, 10), "0.01"))
    cases.append(_case(used, told, after(told, 40), after(told, 35), "0.01"))

    # the year without use, measured at intimation or on the as-of date
    for last_use, days_around in (
        (
            date(2025, 12, 1),
            (
                date(2026, 11, 30),
                date(2026, 12, 1),
                date(2026, 12, 2),
            ),
        ),
        (
            date(2027, 6, 10),
            (
                date(2028, 6, 8),
                date(2028, 6, 9),
                date(2028, 6, 10),
                date(2028, 6, 11),
            ),
        ),
        (
            date(2028, 2, 29),
            (
                date(2029, 2, 27),
                date(2029, 2, 28),
                date(2029, 3, 1),
                date(2029, 3, 2),
            ),
        ),
    ):
        for day in days_around:
            cases.append(_case(last_use, day, after(day, 10)))
            cases.append(_case(last_use, day, after(day, 31)))
            cases.append(_case(last_use, after(day, -31), day))
            cases.append(_case(last_use, None, day))  # never intimated

    # never intimated, long unused
    cases.append(_case(used, None, date(2027, 6, 1)))
    cases.append(_case(used, None, date(2027, 6, 1), dues="0.01"))

    # used again after the intimation
    cases.append(_case(after(told, 5), told, after(told, 31)))
    cases.append(_case(after(told, 5), told, after(told, 400)))
    return cases


def valid(x):
    intimated = x["intimation_date"]
    replied = x["reply_date"]
    as_of = x["as_of_date"]
    if x["last_use_date"] > as_of or x["outstanding_dues"] < 0:
        return False
    if x["reply_received"]:
        if intimated is None or replied is None:
            return False
        return intimated <= replied <= as_of
    # no reply so far: the date is empty or still to come
    return replied is None or replied > as_of


VERSIONS = [
    Rule(
        id="inactive-card-closure",
        record="20#2",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 20"
        ),
        effective="2025-11-28",
        inputs=(
            Var("last_use_date", "date"),
            Var("intimation_date", "date"),
            Var("reply_received", "bool"),
            Var("reply_date", "date"),
            Var("outstanding_dues", "amount"),
            Var("as_of_date", "date"),
        ),
        outputs=("account_closed",),
        readings={
            "day_after_intimation_is_day_1": _reading(),
            "intimation_day_is_day_1": _reading(intimation_day_counts=True),
            "day_after_intimation_is_day_1_year_unused_by_as_of_date": _reading(
                unused_at_intimation=False
            ),
            "intimation_day_is_day_1_year_unused_by_as_of_date": _reading(
                intimation_day_counts=True, unused_at_intimation=False
            ),
            "day_after_intimation_is_day_1_closure_only_if_every_condition_met": (
                _reading(only_then=True)
            ),
            "intimation_day_is_day_1_closure_only_if_every_condition_met": _reading(
                intimation_day_counts=True, only_then=True
            ),
            "year_unused_with_29_feb_falling_on_1_mar": _reading(
                over_a_year=_past_anniversary_leap_day_to_march
            ),
            "year_unused_counting_the_day_of_last_use": _reading(
                over_a_year=_on_or_past_anniversary
            ),
            "year_unused_as_more_than_365_days": _reading(
                over_a_year=_more_than_365_days
            ),
        },
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "A reply after the 30 days does not lift the duty to close: the text "
            "asks only whether one came within them. Closing before the 30 days "
            "are up without a reply, or without any intimation, is taken as "
            "forbidden, since the text gives the cardholder that time to reply. "
            "The text sets no deadline for closing once the 30 days are up; "
            "closure is taken to be due on any as-of date after them."
        ),
    )
]
