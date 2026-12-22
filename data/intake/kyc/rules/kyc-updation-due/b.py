from rulekit import Rule, Var, at_most

from datetime import date, timedelta

RISK_CATEGORIES = ("low", "medium", "high")
YEARS = {"high": 2, "medium": 8, "low": 10}


def anniversary(start, years, to_march):
    """The same day `years` on; 29 February goes to 1 March or 28 February."""
    try:
        return start.replace(year=start.year + years)
    except ValueError:
        if to_march:
            return date(start.year + years, 3, 1)
        return date(start.year + years, 2, 28)


# The last day of a period of years that runs from a given day.
LAST_DAY = {
    "due_by_anniversary": lambda start, years: anniversary(start, years, False),
    "due_by_anniversary_29_feb_to_1_mar": (
        lambda start, years: anniversary(start, years, True)
    ),
    "due_by_day_before_anniversary": (
        lambda start, years: anniversary(start, years, True) - timedelta(days=1)
    ),
}


def make_reading(last_day):
    def read(x):
        start = x["last_updation_date"]
        if start is None:
            start = x["opening_date"]
        # "At least once in every": an earlier date is allowed.
        return {
            "updation_due_date": at_most(last_day(start, YEARS[x["risk_category"]]))
        }

    return read


def valid(x):
    last = x["last_updation_date"]
    return last is None or last >= x["opening_date"]


def probes():
    dates = (
        (date(2026, 1, 15), None),
        (date(2016, 5, 20), date(2025, 12, 1)),
        (date(2016, 5, 20), date(2016, 5, 20)),
        (date(2024, 2, 29), None),
        (date(2015, 3, 31), date(2024, 2, 29)),
        (date(2025, 12, 31), None),
        (date(2015, 7, 1), None),
    )
    return [
        {
            "risk_category": risk,
            "opening_date": opening,
            "last_updation_date": last,
        }
        for risk in RISK_CATEGORIES
        for opening, last in dates
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="kyc-updation-due",
        record="42#2",
        cite=(
            "RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
            "paragraph 42(1)"
        ),
        effective="2025-11-28",
        inputs=(
            Var("risk_category", "enum", RISK_CATEGORIES),
            Var("opening_date", "date"),
            Var("last_updation_date", "date"),
        ),
        outputs=("updation_due_date",),
        readings={name: make_reading(last_day) for name, last_day in LAST_DAY.items()},
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "The period runs from the last KYC updation, or from opening where "
            "there has been none. Paragraph 42(5)(v) confirms that a bank may "
            "update more often."
        ),
    )
]
