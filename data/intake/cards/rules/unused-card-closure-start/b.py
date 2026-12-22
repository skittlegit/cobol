from datetime import date, timedelta

from rulekit import Rule, Var, exactly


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


def _reading(over_a_year, only_then=False):
    def reading(x):
        # Calls for other reasons are not use, so last_other_call_date is ignored.
        last_use = max(x["last_transaction_date"], x["last_cardholder_process_date"])
        if over_a_year(last_use, x["check_date"]):
            return {
                "closure_process_started": exactly(True),
                "intimation": exactly("before_start"),
            }
        if only_then:
            return {"closure_process_started": exactly(False)}
        return {}

    return reading


def probes():
    cases = []
    for last_use, checks in (
        # an ordinary year: the anniversary is 365 days on
        (
            date(2025, 12, 15),
            (
                date(2026, 6, 15),
                date(2026, 12, 14),
                date(2026, 12, 15),
                date(2026, 12, 16),
                date(2026, 12, 17),
                date(2027, 6, 15),
            ),
        ),
        # a year holding 29 February: the anniversary is 366 days on
        (
            date(2027, 6, 10),
            (
                date(2028, 6, 8),
                date(2028, 6, 9),
                date(2028, 6, 10),
                date(2028, 6, 11),
            ),
        ),
        # last used on 29 February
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
        earlier = last_use - timedelta(days=200)
        for check in checks:
            for transaction, process, call in (
                (last_use, earlier, earlier),  # a transaction is the latest use
                (earlier, last_use, earlier),  # a cardholder process is
                (last_use, earlier, check),  # a later call does not count
                (earlier, last_use, check),
                (last_use, last_use, last_use),
            ):
                cases.append(
                    {
                        "last_transaction_date": transaction,
                        "last_cardholder_process_date": process,
                        "last_other_call_date": call,
                        "check_date": check,
                    }
                )
    return cases


def valid(x):
    return (
        max(
            x["last_transaction_date"],
            x["last_cardholder_process_date"],
            x["last_other_call_date"],
        )
        <= x["check_date"]
    )


VERSIONS = [
    Rule(
        id="unused-card-closure-start",
        record="20#1",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 20"
        ),
        effective="2025-11-28",
        inputs=(
            Var("last_transaction_date", "date"),
            Var("last_cardholder_process_date", "date"),
            Var("last_other_call_date", "date"),
            Var("check_date", "date"),
        ),
        outputs=("closure_process_started", "intimation"),
        readings={
            "after_the_anniversary_of_last_use": _reading(_past_anniversary),
            "after_the_anniversary_with_29_feb_falling_on_1_mar": _reading(
                _past_anniversary_leap_day_to_march
            ),
            "from_the_anniversary_counting_the_day_of_last_use": _reading(
                _on_or_past_anniversary
            ),
            "more_than_365_days_since_last_use": _reading(_more_than_365_days),
            "after_the_anniversary_and_not_sooner": _reading(
                _past_anniversary, only_then=True
            ),
        },
        probes=probes,
        valid=valid,
        invariant_to=("last_other_call_date",),
        invariant_outputs=("closure_process_started", "intimation"),
        source="primary",
        notes=(
            "The text sets no deadline for starting; the process is taken to be "
            "due on any check date by which the card has been unused for more "
            "than a year."
        ),
    )
]
