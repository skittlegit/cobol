from datetime import date, timedelta
from decimal import Decimal

from rulekit import Rule, Var, exactly


def anniversary(day, leap_month=3, leap_day=1):
    """The same day a year later; for 29 February, the day given."""
    try:
        return day.replace(year=day.year + 1)
    except ValueError:
        return date(day.year + 1, leap_month, leap_day)


# Whether a card last used on `last` has, on `day`, been unused for more than a year.
def past_anniversary(last, day):
    return day > anniversary(last)


def past_anniversary_28_february(last, day):
    return day > anniversary(last, 2, 28)


def past_365_days(last, day):
    return (day - last).days > 365


def from_anniversary(last, day):
    return day >= anniversary(last)


def reading(
    over_a_year=past_anniversary,
    year_run_by_intimation=False,
    last_reply_day=30,  # days after the intimation
    late_reply_counts=False,
    unmet_condition_bars=False,
):
    closed = {"account_closed": exactly(True)}
    not_closed = {"account_closed": exactly(False)}
    not_required = not_closed if unmet_condition_bars else {}

    def read(x):
        intimated = x["intimation_date"]
        today = x["as_of_date"]
        if intimated is None:
            # An unused card may be closed only after intimating the cardholder.
            unused = over_a_year(x["last_use_date"], today)
            return not_closed if unused else not_required
        unused = over_a_year(
            x["last_use_date"], intimated if year_run_by_intimation else today
        )
        replied = x["reply_received"]
        reply_date = x["reply_date"]
        if replied and (
            reply_date is None or (reply_date - intimated).days <= last_reply_day
        ):
            return not_required
        if (today - intimated).days <= last_reply_day:
            return not_closed  # the cardholder still has time to reply
        if x["outstanding_dues"] > 0 or not unused:
            return not_required
        if replied and late_reply_counts:
            return not_required
        return closed

    return read


def valid(x):
    intimated = x["intimation_date"]
    reply_date = x["reply_date"]
    today = x["as_of_date"]
    if x["last_use_date"] > today or x["outstanding_dues"] < 0:
        return False
    if intimated is not None and intimated > today:
        return False
    if x["reply_received"]:
        if intimated is None or reply_date is None:
            return False
        return intimated <= reply_date <= today
    return True  # without a reply, the reply date means nothing and is not read


def case(last_use, intimated, today, reply=None, dues="0"):
    return {
        "last_use_date": last_use,
        "intimation_date": intimated,
        "reply_received": reply is not None,
        # Every input must be a date: without a reply, the as-of date fills in.
        "reply_date": today if reply is None else reply,
        "outstanding_dues": Decimal(dues),
        "as_of_date": today,
    }


def probes():
    def days(count):
        return timedelta(days=count)

    used = date(2024, 12, 1)
    told = date(2026, 1, 10)
    cases = []
    # The 30 days, with and without dues.
    for after in (0, 1, 28, 29, 30, 31, 32, 60):
        for dues in ("0", "0.01", "500"):
            cases.append(case(used, told, told + days(after), dues=dues))
    # A reply inside, at the edge of and after the 30 days.
    for reply in (0, 5, 28, 29, 30, 31, 32):
        for after in (29, 30, 31, 32, 45):
            if reply <= after:
                cases.append(case(used, told, told + days(after), told + days(reply)))
    cases.append(case(used, told, told + days(45), told + days(5), "500"))
    cases.append(case(used, told, told + days(45), told + days(35), "500"))
    # The year without use: an ordinary one, one containing 29 February, and one
    # starting on 29 February; ending around the as-of date or the intimation.
    for last in (date(2025, 1, 20), date(2027, 6, 10), date(2028, 2, 29)):
        for after in (-2, -1, 0, 1, 2):
            edge = anniversary(last) + days(after)
            cases.append(case(last, edge - days(40), edge))
            cases.append(case(last, edge, edge + days(40)))
    # Use after the intimation.
    cases.append(case(told + days(10), told, told + days(40)))
    return cases


VERSIONS: list[Rule] = [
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
            "30 days are counted from the day after the intimation": reading(),
            "the day of intimation is the first of the 30 days": reading(
                last_reply_day=29
            ),
            "a reply after the 30 days but before closure also counts": reading(
                late_reply_counts=True
            ),
            "a reply, unpaid dues or use within the year bars closure": reading(
                unmet_condition_bars=True
            ),
            "the year without use must have run by the intimation": reading(
                year_run_by_intimation=True
            ),
            "a year from 29 February ends on 28 February": reading(
                over_a_year=past_anniversary_28_february
            ),
            "a year without use is 365 days": reading(over_a_year=past_365_days),
            "the day of last use is the first day of the year": reading(
                over_a_year=from_anniversary
            ),
        },
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "Each reading after the first departs from it on the one point it names. "
            "The first takes the year to end on the anniversary of last use (1 March "
            "for 29 February) and to be measured on the as-of date, a late reply not "
            "to count, and a reply, unpaid dues or recent use to lift the duty to "
            "close without barring closure."
        ),
    )
]
