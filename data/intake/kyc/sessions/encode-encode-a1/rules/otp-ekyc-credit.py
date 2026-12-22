from rulekit import Rule, Var, exactly

from decimal import Decimal

BALANCE_LIMIT = Decimal("100000")
CREDITS_LIMIT = Decimal("200000")
IDENTIFICATIONS = ("none", "repeat_otp_ekyc", "paragraph_23", "v_cip")
FULL_CDD = ("paragraph_23", "v_cip")


def _reading(credits_limit_ends_with_cdd):
    def reading(x):
        if not (x["opened_with_otp_ekyc"] and x["opened_non_face_to_face"]):
            return {}
        cdd_done = x["later_identification"] in FULL_CDD
        balance = x["aggregate_balance_before"] + x["credit_amount"]
        credits = x["year_credits_before"] + x["credit_amount"]
        over_balance = not cdd_done and balance > BALANCE_LIMIT
        over_credits = credits > CREDITS_LIMIT and not (
            cdd_done and credits_limit_ends_with_cdd
        )
        if over_balance or over_credits:
            return {"credit_allowed": exactly(False)}
        return {}  # nothing obliges the bank to accept a credit within the limits

    return reading


def _valid(x):
    return (
        x["credit_amount"] > 0
        and x["year_credits_before"] >= 0
    )


def _case(balance, credits, amount, **changes):
    case = {
        "opened_with_otp_ekyc": True,
        "opened_non_face_to_face": True,
        "later_identification": "none",
        "aggregate_balance_before": Decimal(balance),
        "year_credits_before": Decimal(credits),
        "credit_amount": Decimal(amount),
    }
    case.update(changes)
    return case


def probes():
    amounts = [
        # the balance limit, reached and passed
        ("90000", "90000", "9999.99"),
        ("90000", "90000", "10000"),
        ("90000", "90000", "10000.01"),
        ("100000", "100000", "0.01"),
        ("100000.01", "100000.01", "1"),
        ("0", "0", "100000"),
        ("0", "0", "100000.01"),
        # the yearly credits limit, reached and passed
        ("10000", "190000", "9999.99"),
        ("10000", "190000", "10000"),
        ("10000", "190000", "10000.01"),
        ("0", "200000", "0.01"),
        # both limits passed
        ("95000", "195000", "5000.01"),
    ]
    cases = [
        _case(*amount, later_identification=identification)
        for amount in amounts
        for identification in IDENTIFICATIONS
    ]
    for amount in (("90000", "90000", "10000.01"), ("10000", "190000", "10000.01")):
        cases.append(_case(*amount, opened_with_otp_ekyc=False))
        cases.append(_case(*amount, opened_non_face_to_face=False))
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="otp-ekyc-credit",
        record="25#4",
        cite="RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
        "paragraph 25(3) and (4)",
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
            "both limits end once identification under paragraph 23 or V-CIP is done": (
                _reading(credits_limit_ends_with_cdd=True)
            ),
            "only the balance limit ends with that identification; the yearly credits "
            "limit stays with an account opened by OTP e-KYC": (
                _reading(credits_limit_ends_with_cdd=False)
            ),
        },
        probes=probes,
        valid=_valid,
        source="primary",
        notes="A repeat OTP e-KYC is not the CDD paragraph 25(6) asks for. Paragraph "
        "42(3)(vi) disapplies paragraph 25 to updation by OTP e-KYC; it does not lift "
        "the conditions from an account that was opened by OTP e-KYC.",
    )
]
