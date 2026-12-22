from rulekit import Rule, Var, exactly

from datetime import date, timedelta
from decimal import Decimal

IDENTIFICATIONS = ("none", "repeat_otp_ekyc", "paragraph_23", "v_cip")
FULL_CDD = ("paragraph_23", "v_cip")
ACCOUNT_TYPES = ("deposit", "borrowal")
BALANCE_LIMIT = Decimal(100000)


def anniversary(start, years, to_march):
    """The same day `years` on; 29 February goes to 1 March or 28 February."""
    try:
        return start.replace(year=start.year + years)
    except ValueError:
        if to_march:
            return date(start.year + years, 3, 1)
        return date(start.year + years, 2, 28)


# The last day of a period of years that starts on a given day.
LAST_DAY = {
    "year_ends_on_anniversary": lambda start, years: anniversary(start, years, False),
    "year_ends_on_anniversary_29_feb_to_1_mar": (
        lambda start, years: anniversary(start, years, True)
    ),
    "year_ends_day_before_anniversary": (
        lambda start, years: anniversary(start, years, True) - timedelta(days=1)
    ),
}


def make_reading(last_day, balance_stops_borrowal):
    def read(x):
        if not (x["opened_with_otp_ekyc"] and x["opened_non_face_to_face"]):
            return {}
        if x["later_identification"] in FULL_CDD:
            return {}
        over_a_year = x["as_of_date"] > last_day(x["opening_date"], 1)
        over_balance = x["aggregate_balance"] > BALANCE_LIMIT and (
            x["account_type"] == "deposit" or balance_stops_borrowal
        )
        if over_a_year or over_balance:
            return {"operation_allowed": exactly(False)}
        return {}  # otherwise the text does not say the account must operate

    return read


READINGS = {}
for _count, _last_day in LAST_DAY.items():
    READINGS[f"{_count}__excess_balance_stops_any_account"] = make_reading(
        _last_day, True
    )
    READINGS[f"{_count}__excess_balance_stops_deposit_accounts_only"] = make_reading(
        _last_day, False
    )


def valid(x):
    return x["as_of_date"] >= x["opening_date"]


def case(opening, as_of, balance="50000", **changes):
    x = {
        "opened_with_otp_ekyc": True,
        "opened_non_face_to_face": True,
        "account_type": "deposit",
        "opening_date": opening,
        "as_of_date": as_of,
        "aggregate_balance": Decimal(balance),
        "later_identification": "none",
    }
    x.update(changes)
    return x


def probes():
    opened = date(2025, 12, 10)
    leap = date(2028, 2, 29)
    cases = []
    for account in ACCOUNT_TYPES:
        for as_of in (
            opened,
            date(2026, 12, 8),
            date(2026, 12, 9),
            date(2026, 12, 10),
            date(2026, 12, 11),
            date(2027, 12, 11),
        ):
            cases.append(case(opened, as_of, account_type=account))
        for as_of in (
            date(2029, 2, 27),
            date(2029, 2, 28),
            date(2029, 3, 1),
            date(2029, 3, 2),
        ):
            cases.append(case(leap, as_of, account_type=account))
        for balance in ("99999.99", "100000", "100000.01"):
            for identification in IDENTIFICATIONS:
                cases.append(
                    case(
                        opened,
                        date(2026, 6, 1),
                        balance,
                        account_type=account,
                        later_identification=identification,
                    )
                )
        for identification in IDENTIFICATIONS:
            cases.append(
                case(
                    opened,
                    date(2026, 12, 11),
                    account_type=account,
                    later_identification=identification,
                )
            )
    for otp, remote in ((True, False), (False, True), (False, False)):
        for as_of, balance in (
            (date(2026, 12, 11), "50000"),
            (date(2026, 6, 1), "100000.01"),
        ):
            cases.append(
                case(
                    opened,
                    as_of,
                    balance,
                    opened_with_otp_ekyc=otp,
                    opened_non_face_to_face=remote,
                )
            )
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="otp-ekyc-operation",
        record="25#5",
        cite=(
            "RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
            "paragraph 25(3) and (6)"
        ),
        effective="2025-11-28",
        inputs=(
            Var("opened_with_otp_ekyc", "bool"),
            Var("opened_non_face_to_face", "bool"),
            Var("account_type", "enum", ACCOUNT_TYPES),
            Var("opening_date", "date"),
            Var("as_of_date", "date"),
            Var("aggregate_balance", "amount"),
            Var("later_identification", "enum", IDENTIFICATIONS),
        ),
        outputs=("operation_allowed",),
        readings=READINGS,
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "Only identification under paragraph 23 or by V-CIP ends either "
            "stop; a repeat OTP e-KYC does not."
        ),
    )
]
