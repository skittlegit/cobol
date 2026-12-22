from rulekit import Rule, Var, at_most, exactly

from datetime import date, timedelta
from itertools import product

FIXED_DATE = date(2026, 6, 30)
ONE_DAY = timedelta(days=1)


def _next_year(day, leap_day_to_march):
    """The same date a year later; 29 February has none."""
    try:
        return day.replace(year=day.year + 1)
    except ValueError:
        if leap_day_to_march:
            return date(day.year + 1, 3, 1)
        return date(day.year + 1, 2, 28)


YEAR_END = {
    "the due day is the first day of the year": (
        lambda due: _next_year(due, True) - ONE_DAY
    ),
    "the year ends on the same date a year later, 28 February for a leap day": (
        lambda due: _next_year(due, False)
    ),
    "the year ends on the same date a year later, 1 March for a leap day": (
        lambda due: _next_year(due, True)
    ),
}
DEADLINE = {
    "the bank may ask for updation earlier": at_most,
    "the customer is given the whole period": exactly,
}
TRANSACTIONS = {
    "transactions must be allowed until the period ends": False,
    "transactions must be allowed without a time limit": True,
}
OTHER_CUSTOMERS = {
    "nothing is said here of other customers": False,
    "other customers must be updated by the due date": True,
}


def _reading(year_end, deadline, always_allowed, others_bound):
    def reading(x):
        due = x["updation_due_date"]
        if not (x["is_individual"] and x["risk_category"] == "low"):
            return {"updation_deadline": at_most(due)} if others_bound else {}
        limit = max(year_end(due), FIXED_DATE)
        required = {"updation_deadline": deadline(limit)}
        if always_allowed or x["transaction_date"] <= limit:
            required["transaction_allowed"] = exactly(True)
        return required

    return reading


def _case(due, transaction, **changes):
    case = {
        "is_individual": True,
        "risk_category": "low",
        "updation_due_date": due,
        "transaction_date": transaction,
        "kyc_updated": False,
    }
    case.update(changes)
    return case


def probes():
    dates = [
        # fallen due long ago: 30 June 2026 is the later date
        (date(2019, 5, 1), date(2025, 12, 1)),
        (date(2019, 5, 1), date(2026, 6, 29)),
        (date(2019, 5, 1), date(2026, 6, 30)),
        (date(2019, 5, 1), date(2026, 7, 1)),
        # one year from the due date falls about 30 June 2026
        (date(2025, 6, 29), date(2026, 6, 30)),
        (date(2025, 6, 30), date(2026, 6, 30)),
        (date(2025, 6, 30), date(2026, 7, 1)),
        (date(2025, 7, 1), date(2026, 6, 30)),
        (date(2025, 7, 1), date(2026, 7, 1)),
        (date(2025, 7, 1), date(2026, 7, 2)),
        (date(2025, 7, 2), date(2026, 7, 1)),
        # one year from the due date is the later date
        (date(2026, 3, 10), date(2026, 3, 9)),
        (date(2026, 3, 10), date(2026, 3, 10)),
        (date(2026, 3, 10), date(2026, 3, 11)),
        (date(2026, 3, 10), date(2027, 3, 9)),
        (date(2026, 3, 10), date(2027, 3, 10)),
        (date(2026, 3, 10), date(2027, 3, 11)),
        # due on 29 February
        (date(2028, 2, 29), date(2029, 2, 28)),
        (date(2028, 2, 29), date(2029, 3, 1)),
        (date(2028, 2, 29), date(2029, 3, 2)),
    ]
    cases = [
        _case(due, transaction, kyc_updated=updated)
        for due, transaction in dates
        for updated in (False, True)
    ]
    for individual, risk in product((True, False), ("low", "medium", "high")):
        for transaction in (date(2026, 3, 10), date(2026, 3, 11)):
            cases.append(
                _case(
                    date(2026, 3, 10),
                    transaction,
                    is_individual=individual,
                    risk_category=risk,
                )
            )
    return cases


READINGS = {
    "; ".join(names): _reading(
        YEAR_END[names[0]],
        DEADLINE[names[1]],
        TRANSACTIONS[names[2]],
        OTHER_CUSTOMERS[names[3]],
    )
    for names in product(YEAR_END, DEADLINE, TRANSACTIONS, OTHER_CUSTOMERS)
}


VERSIONS: list[Rule] = [
    Rule(
        id="kyc-overdue-treatment",
        record="42#4",
        cite="RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
        "paragraph 42(2)",
        effective="2025-11-28",
        inputs=(
            Var("is_individual", "bool"),
            Var("risk_category", "enum", ("low", "medium", "high")),
            Var("updation_due_date", "date"),
            Var("transaction_date", "date"),
            Var("kyc_updated", "bool"),
        ),
        outputs=("updation_deadline", "transaction_allowed"),
        readings=READINGS,
        probes=probes,
        source="primary",
        notes="The text does not say that transactions must be refused once the period "
        "has ended, so a transaction allowed then is not constrained.",
    )
]
