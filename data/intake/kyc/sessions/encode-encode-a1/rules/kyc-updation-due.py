from rulekit import Rule, Var, at_most

from datetime import date, timedelta

YEARS = {"low": 10, "medium": 8, "high": 2}
ONE_DAY = timedelta(days=1)


def _anniversary(day, years, leap_day_to_march):
    """The same date some years later; 29 February may have none."""
    try:
        return day.replace(year=day.year + years)
    except ValueError:
        if leap_day_to_march:
            return date(day.year + years, 3, 1)
        return date(day.year + years, 2, 28)


def _reading(latest_due):
    def reading(x):
        start = x["last_updation_date"]
        if start is None:
            start = x["opening_date"]
        # 'At least once in every': an earlier due date is allowed.
        latest = latest_due(start, YEARS[x["risk_category"]])
        return {"updation_due_date": at_most(latest)}

    return reading


def _valid(x):
    updated = x["last_updation_date"]
    return updated is None or updated >= x["opening_date"]


def probes():
    dates = [
        (date(2025, 12, 1), None),
        (date(2016, 1, 15), None),
        (date(2016, 1, 15), date(2016, 1, 15)),
        (date(2016, 1, 15), date(2024, 3, 31)),
        (date(2016, 1, 15), date(2025, 12, 1)),
        # 29 February: no such date 2 or 10 years later, but one 8 years later
        (date(2024, 2, 29), None),
        (date(2016, 1, 15), date(2024, 2, 29)),
        (date(2023, 2, 28), None),
        (date(2023, 3, 1), None),
        (date(2023, 12, 31), None),
    ]
    return [
        {
            "risk_category": risk,
            "opening_date": opening,
            "last_updation_date": updated,
        }
        for risk in YEARS
        for opening, updated in dates
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="kyc-updation-due",
        record="42#2",
        cite="RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
        "paragraph 42(1)",
        effective="2025-11-28",
        inputs=(
            Var("risk_category", "enum", ("low", "medium", "high")),
            Var("opening_date", "date"),
            Var("last_updation_date", "date"),
        ),
        outputs=("updation_due_date",),
        readings={
            "the starting day is the first day of the period, which ends the day "
            "before the same date": _reading(
                lambda day, years: _anniversary(day, years, True) - ONE_DAY
            ),
            "the period ends on the same date, 28 February for a leap day": _reading(
                lambda day, years: _anniversary(day, years, False)
            ),
            "the period ends on the same date, 1 March for a leap day": _reading(
                lambda day, years: _anniversary(day, years, True)
            ),
        },
        probes=probes,
        valid=_valid,
        source="primary",
        notes="The period runs from the last KYC updation, or from opening if there "
        "has been none. Paragraph 42(2) gives low-risk individuals time after the due "
        "date; it does not move the due date.",
    )
]
