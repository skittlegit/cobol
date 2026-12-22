from rulekit import Rule, Var, exactly

from datetime import date, timedelta
from decimal import Decimal
from itertools import product

BALANCE_LIMIT = Decimal("100000")
IDENTIFICATIONS = ("none", "repeat_otp_ekyc", "paragraph_23", "v_cip")
FULL_CDD = ("paragraph_23", "v_cip")
ONE_DAY = timedelta(days=1)


def _anniversary(day, years, leap_day_to_march):
    """The same date some years later; 29 February may have none."""
    try:
        return day.replace(year=day.year + years)
    except ValueError:
        if leap_day_to_march:
            return date(day.year + years, 3, 1)
        return date(day.year + years, 2, 28)


# The last day on which the account has operated for no more than one year.
LAST_DAY = {
    "the opening day is the first day of the year": (
        lambda opening: _anniversary(opening, 1, True) - ONE_DAY
    ),
    "the year ends on the same date a year later, 28 February for a leap day": (
        lambda opening: _anniversary(opening, 1, False)
    ),
    "the year ends on the same date a year later, 1 March for a leap day": (
        lambda opening: _anniversary(opening, 1, True)
    ),
}
BALANCE_SCOPE = {
    "an excess balance stops every account opened by OTP e-KYC": (
        "deposit",
        "borrowal",
    ),
    "an excess balance stops deposit accounts only": ("deposit",),
}


def _reading(last_day, stopped_by_balance):
    def reading(x):
        if not (x["opened_with_otp_ekyc"] and x["opened_non_face_to_face"]):
            return {}
        if x["later_identification"] in FULL_CDD:
            return {}
        over_balance = (
            x["aggregate_balance"] > BALANCE_LIMIT
            and x["account_type"] in stopped_by_balance
        )
        over_a_year = x["as_of_date"] > last_day(x["opening_date"])
        if over_balance or over_a_year:
            return {"operation_allowed": exactly(False)}
        return {}

    return reading


def _valid(x):
    return x["as_of_date"] >= x["opening_date"]


def _case(**changes):
    case = {
        "opened_with_otp_ekyc": True,
        "opened_non_face_to_face": True,
        "account_type": "deposit",
        "opening_date": date(2026, 1, 15),
        "as_of_date": date(2026, 6, 15),
        "aggregate_balance": Decimal("50000"),
        "later_identification": "none",
    }
    case.update(changes)
    return case


def probes():
    cases = []
    for account in ("deposit", "borrowal"):
        for balance in ("99999.99", "100000", "100000.01"):
            for identification in IDENTIFICATIONS:
                cases.append(
                    _case(
                        account_type=account,
                        aggregate_balance=Decimal(balance),
                        later_identification=identification,
                    )
                )
        for as_of in (
            date(2026, 1, 15),
            date(2027, 1, 14),
            date(2027, 1, 15),
            date(2027, 1, 16),
        ):
            for identification in IDENTIFICATIONS:
                cases.append(
                    _case(
                        account_type=account,
                        as_of_date=as_of,
                        later_identification=identification,
                    )
                )
    for as_of in (
        date(2029, 2, 27),
        date(2029, 2, 28),
        date(2029, 3, 1),
        date(2029, 3, 2),
    ):
        cases.append(_case(opening_date=date(2028, 2, 29), as_of_date=as_of))
    for changes in (
        {"as_of_date": date(2027, 1, 16)},
        {"aggregate_balance": Decimal("100000.01")},
    ):
        cases.append(_case(opened_with_otp_ekyc=False, **changes))
        cases.append(_case(opened_non_face_to_face=False, **changes))
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="otp-ekyc-operation",
        record="25#5",
        cite="RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
        "paragraph 25(3) and (6)",
        effective="2025-11-28",
        inputs=(
            Var("opened_with_otp_ekyc", "bool"),
            Var("opened_non_face_to_face", "bool"),
            Var("account_type", "enum", ("deposit", "borrowal")),
            Var("opening_date", "date"),
            Var("as_of_date", "date"),
            Var("aggregate_balance", "amount"),
            Var("later_identification", "enum", IDENTIFICATIONS),
        ),
        outputs=("operation_allowed",),
        readings={
            f"{period}; {scope}": _reading(last_day, stopped)
            for (period, last_day), (scope, stopped) in product(
                LAST_DAY.items(), BALANCE_SCOPE.items()
            )
        },
        probes=probes,
        valid=_valid,
        marks={"aggregate_balance": (BALANCE_LIMIT,)},
        source="primary",
        notes="A repeat OTP e-KYC is neither identification under paragraph 23 nor "
        "V-CIP, so it lifts neither limit.",
    )
]
