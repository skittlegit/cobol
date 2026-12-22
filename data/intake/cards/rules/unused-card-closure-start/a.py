from datetime import date, timedelta
from itertools import product

from rulekit import Rule, Var, exactly


def anniversary(day, leap_month=3, leap_day=1):
    """The same day a year later; for 29 February, the day given."""
    try:
        return day.replace(year=day.year + 1)
    except ValueError:
        return date(day.year + 1, leap_month, leap_day)


# Whether a card last used on `last` has, on `day`, been unused for more than a year.
YEARS = {
    "a year ends on the anniversary of last use (1 March for 29 February)": (
        lambda last, day: day > anniversary(last)
    ),
    "a year ends on the anniversary of last use (28 February for 29 February)": (
        lambda last, day: day > anniversary(last, 2, 28)
    ),
    "a year is 365 days": lambda last, day: (day - last).days > 365,
    "the day of last use is the first day of the year": (
        lambda last, day: day >= anniversary(last)
    ),
}

# (start required once the year has passed, start barred until then)
DUTIES = {
    "the process must start then, and nothing is said of starting sooner": (True, False),
    "the process must start then, and may not start sooner": (True, True),
    "the cardholder must be intimated then, and the start may follow": (False, False),
}


def reading(over_a_year, start_required, sooner_barred):
    def read(x):
        last_use = max(x["last_transaction_date"], x["last_cardholder_process_date"])
        if over_a_year(last_use, x["check_date"]):
            required = {"intimation": exactly("before_start")}
            if start_required:
                required["closure_process_started"] = exactly(True)
            return required
        if sooner_barred:
            return {"closure_process_started": exactly(False)}
        return {}

    return read


def valid(x):
    return x["check_date"] >= max(
        x["last_transaction_date"],
        x["last_cardholder_process_date"],
        x["last_other_call_date"],
    )


def probes():
    # An ordinary year, a year containing 29 February, and a 29 February start.
    cases = []
    for last in (date(2024, 12, 15), date(2027, 6, 10), date(2028, 2, 29)):
        older = last - timedelta(days=100)
        for days in (-2, -1, 0, 1, 2, 30):
            check = anniversary(last) + timedelta(days=days)
            recent = check - timedelta(days=5)
            for transaction, process, call in (
                (last, older, older),
                (older, last, older),
                (last, older, recent),
                (older, last, recent),
                (recent, last, older),
                (last, recent, older),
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


VERSIONS: list[Rule] = [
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
            f"{year}; {duty}": reading(YEARS[year], *DUTIES[duty])
            for year, duty in product(YEARS, DUTIES)
        },
        probes=probes,
        valid=valid,
        invariant_to=("last_other_call_date",),
        invariant_outputs=("closure_process_started", "intimation"),
        source="primary",
        notes=(
            "Last use is the later of the last transaction and the last process the "
            "cardholder initiated; calls for other reasons are not use (paragraph "
            "20, Explanation)."
        ),
    )
]
