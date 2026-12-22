from rulekit import Rule, Var, at_most, exactly

from datetime import date, timedelta

RISK_CATEGORIES = ("low", "medium", "high")
FIXED_DATE = date(2026, 6, 30)


def anniversary(start, years, to_march):
    """The same day `years` on; 29 February goes to 1 March or 28 February."""
    try:
        return start.replace(year=start.year + years)
    except ValueError:
        if to_march:
            return date(start.year + years, 3, 1)
        return date(start.year + years, 2, 28)


# The last day "within one year of its falling due".
LAST_DAY = {
    "year_ends_on_anniversary": lambda due: anniversary(due, 1, False),
    "year_ends_on_anniversary_29_feb_to_1_mar": lambda due: anniversary(due, 1, True),
    "year_ends_day_before_anniversary": (
        lambda due: anniversary(due, 1, True) - timedelta(days=1)
    ),
}
# Whether the customer is to have the whole period, or it only bounds the bank.
DEADLINE = {
    "customer_has_the_whole_period": exactly,
    "period_is_an_outer_limit": at_most,
}
# Whether "allow all transactions" lasts only as long as the period.
ALLOWANCE = {
    "transactions_allowed_during_the_period": False,
    "transactions_allowed_without_end": True,
}


def make_reading(last_day, deadline, without_end):
    def read(x):
        if not (x["is_individual"] and x["risk_category"] == "low"):
            return {}
        last = max(last_day(x["updation_due_date"]), FIXED_DATE)
        required = {"updation_deadline": deadline(last)}
        if x["kyc_updated"] or without_end or x["transaction_date"] <= last:
            required["transaction_allowed"] = exactly(True)
        return required

    return read


READINGS = {
    f"{count}__{period}__{allowance}": make_reading(last_day, deadline, without_end)
    for count, last_day in LAST_DAY.items()
    for period, deadline in DEADLINE.items()
    for allowance, without_end in ALLOWANCE.items()
}


def case(due, transaction, **changes):
    x = {
        "is_individual": True,
        "risk_category": "low",
        "updation_due_date": due,
        "transaction_date": transaction,
        "kyc_updated": False,
    }
    x.update(changes)
    return x


def probes():
    cases = []
    # Fallen due long before the Directions: the fixed date is later.
    for day in (
        date(2025, 12, 1),
        date(2026, 6, 29),
        date(2026, 6, 30),
        date(2026, 7, 1),
    ):
        cases.append(case(date(2020, 3, 15), day))
    # Where the year overtakes the fixed date.
    for due in (
        date(2025, 6, 29),
        date(2025, 6, 30),
        date(2025, 7, 1),
        date(2025, 7, 2),
    ):
        for day in (
            date(2026, 6, 30),
            date(2026, 7, 1),
            date(2026, 7, 2),
            date(2026, 7, 3),
        ):
            cases.append(case(due, day))
    # The year is later; before, on and after the due date and the year's end.
    due = date(2026, 1, 10)
    for day in (
        date(2026, 1, 9),
        date(2026, 1, 10),
        date(2026, 1, 11),
        date(2026, 7, 1),
        date(2027, 1, 8),
        date(2027, 1, 9),
        date(2027, 1, 10),
        date(2027, 1, 11),
    ):
        cases.append(case(due, day))
        cases.append(case(due, day, kyc_updated=True))
    # Due on 29 February.
    for day in (
        date(2029, 2, 27),
        date(2029, 2, 28),
        date(2029, 3, 1),
        date(2029, 3, 2),
    ):
        cases.append(case(date(2028, 2, 29), day))
    # Customers the paragraph does not cover.
    for individual, risk in (
        (True, "medium"),
        (True, "high"),
        (False, "low"),
        (False, "medium"),
        (False, "high"),
    ):
        cases.append(
            case(due, date(2026, 7, 1), is_individual=individual, risk_category=risk)
        )
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="kyc-overdue-treatment",
        record="42#4",
        cite=(
            "RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
            "paragraph 42(2)"
        ),
        effective="2025-11-28",
        inputs=(
            Var("is_individual", "bool"),
            Var("risk_category", "enum", RISK_CATEGORIES),
            Var("updation_due_date", "date"),
            Var("transaction_date", "date"),
            Var("kyc_updated", "bool"),
        ),
        outputs=("updation_deadline", "transaction_allowed"),
        readings=READINGS,
        probes=probes,
        source="primary",
        notes=(
            "Clause 42#6 extends the same treatment to updations already due, so "
            "no due date is too early. For other customers these clauses say "
            "nothing. After the period, whether transactions may be refused is "
            "left open by the reading that ends the allowance with it."
        ),
    )
]
