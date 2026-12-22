from rulekit import Rule, Var, exactly

from decimal import Decimal

IDENTIFICATIONS = ("none", "repeat_otp_ekyc", "paragraph_23", "v_cip")
FULL_CDD = ("paragraph_23", "v_cip")
BALANCE_LIMIT = Decimal(100000)
YEAR_CREDIT_LIMIT = Decimal(200000)


def make_reading(cdd_lifts_balance_limit, cdd_lifts_credit_limit):
    def read(x):
        if not (x["opened_with_otp_ekyc"] and x["opened_non_face_to_face"]):
            return {}
        full_cdd = x["later_identification"] in FULL_CDD
        balance_after = x["aggregate_balance_before"] + x["credit_amount"]
        credits_after = x["year_credits_before"] + x["credit_amount"]
        over_balance = balance_after > BALANCE_LIMIT and not (
            full_cdd and cdd_lifts_balance_limit
        )
        over_credits = credits_after > YEAR_CREDIT_LIMIT and not (
            full_cdd and cdd_lifts_credit_limit
        )
        if over_balance or over_credits:
            return {"credit_allowed": exactly(False)}
        return {}  # within the limits the text does not say

    return read


def valid(x):
    return x["credit_amount"] > 0 and x["year_credits_before"] >= 0


def case(balance, year_credits, credit, **changes):
    x = {
        "opened_with_otp_ekyc": True,
        "opened_non_face_to_face": True,
        "later_identification": "none",
        "aggregate_balance_before": Decimal(balance),
        "year_credits_before": Decimal(year_credits),
        "credit_amount": Decimal(credit),
    }
    x.update(changes)
    return x


def probes():
    amounts = [
        # balance limit, credits well inside theirs
        ("90000", "90000", "9999.99"),
        ("90000", "90000", "10000"),
        ("90000", "90000", "10000.01"),
        ("0", "0", "100000"),
        ("0", "0", "100000.01"),
        ("100000", "100000", "1"),
        ("100000.01", "100001", "1"),
        # yearly credit limit, balance well inside its own
        ("5000", "190000", "9999.99"),
        ("5000", "190000", "10000"),
        ("5000", "190000", "10000.01"),
        ("0", "200000", "0.01"),
        # both
        ("95000", "195000", "5000"),
        ("95000", "195000", "5000.01"),
    ]
    cases = []
    for balance, year_credits, credit in amounts:
        for identification in IDENTIFICATIONS:
            cases.append(
                case(
                    balance,
                    year_credits,
                    credit,
                    later_identification=identification,
                )
            )
    for otp, remote in ((True, False), (False, True), (False, False)):
        for balance, year_credits, credit in (
            ("90000", "90000", "10000.01"),
            ("5000", "190000", "10000.01"),
        ):
            cases.append(
                case(
                    balance,
                    year_credits,
                    credit,
                    opened_with_otp_ekyc=otp,
                    opened_non_face_to_face=remote,
                )
            )
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="otp-ekyc-credit",
        record="25#4",
        cite=(
            "RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
            "paragraph 25(3) and (4)"
        ),
        effective="2025-11-28",
        inputs=(
            Var("opened_with_otp_ekyc", "bool"),
            Var("opened_non_face_to_face", "bool"),
            Var("later_identification", "enum", IDENTIFICATIONS),
            Var("aggregate_balance_before", "amount"),
            Var("year_credits_before", "amount"),
            Var("credit_amount", "amount"),
        ),
        outputs=("credit_allowed",),
        readings={
            "full_cdd_lifts_both_limits": make_reading(True, True),
            "full_cdd_lifts_only_the_balance_limit": make_reading(True, False),
            "limits_bind_the_account_even_after_full_cdd": make_reading(False, False),
        },
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "Full CDD is identification under paragraph 23 or by V-CIP, as "
            "paragraph 25(6) has it. A repeat OTP e-KYC is neither; paragraph "
            "42(3)(vi) keeps an updation by OTP from bringing an account under "
            "paragraph 25, and does not release one opened that way."
        ),
    )
]
