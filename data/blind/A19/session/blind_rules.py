"""RBI KYC rules (Commercial Banks - KYC Directions, 2025) as executable checks.

Every rule here has text only in kyc2025 (RBI/DOR/2025-26/169, 2025-11-28, in
force from that date), so each rule has a single version effective 2025-11-28.
See NOTES.md for the readings chosen and why.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from rulekit import ANYTHING, Rule, Var, exactly

KYC2025 = "2025-11-28"
DAY = timedelta(days=1)

# How a period of N years that begins on a given day is counted.
#   start_counted:  the start day is day one; the period ends the day before
#                   the anniversary (29 Feb -> period ends 28 Feb).
#   start_excluded: the start day is excluded (General Clauses Act style); the
#                   period ends on the anniversary (29 Feb -> 28 Feb).
COUNTINGS = ("start_counted", "start_excluded")


def _anniversary(d: date, years: int, feb29: str) -> date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:  # 29 February into a common year
        return date(d.year + years, 3, 1) if feb29 == "mar1" else date(d.year + years, 2, 28)


def first_day_after(start: date, years: int, counting: str) -> date:
    """First day outside a period of `years` years beginning on `start`."""
    if counting == "start_counted":
        return _anniversary(start, years, "mar1")
    return _anniversary(start, years, "feb28") + DAY


def _amounts_nonneg(*names: str):
    def valid(x: dict[str, Any]) -> bool:
        return all(x[n] >= 0 for n in names)

    return valid


def _date_probes(starts: list[date], years: tuple[int, ...], extra: list[date] = ()) -> list[tuple[date, date]]:
    """(start, check) pairs on both sides of each period end, for every counting."""
    pairs: list[tuple[date, date]] = []
    for s in starts:
        checks = {s, s + DAY}
        for y in years:
            for c in COUNTINGS:
                f = first_day_after(s, y, c)
                checks |= {f - 2 * DAY, f - DAY, f, f + DAY}
        checks |= {e for e in extra if e >= s}
        pairs += [(s, c) for c in sorted(checks) if c >= s]
    return pairs


# ---------------------------------------------------------------------------
# otp-balance-cap: kyc2025 para 25(3)
# ---------------------------------------------------------------------------

ONE_LAKH = Decimal("100000")


def _otp_balance_all_deposits(x: dict[str, Any]) -> dict:
    total = x["savings_balance"] + x["term_balance"]
    if total > ONE_LAKH and not x["cdd_done"]:
        return {"ceased": exactly(True)}
    return {"ceased": ANYTHING}


def _otp_balance_probes() -> list[dict]:
    pairs = [
        (Decimal("0"), Decimal("0")),
        (Decimal("100000"), Decimal("0")),
        (Decimal("100000.01"), Decimal("0")),
        (Decimal("0"), Decimal("100000")),
        (Decimal("0"), Decimal("100000.01")),
        (Decimal("60000"), Decimal("40000")),
        (Decimal("60000"), Decimal("40000.01")),
        (Decimal("99999.99"), Decimal("0")),
        (Decimal("90000"), Decimal("20000")),
        (Decimal("150000"), Decimal("50000")),
    ]
    return [
        {"savings_balance": s, "term_balance": t, "cdd_done": cdd}
        for s, t in pairs
        for cdd in (False, True)
    ]


OTP_BALANCE_CAP = Rule(
    id="otp-balance-cap",
    record="KYC-otp-balance",
    cite="kyc2025 (RBI/DOR/2025-26/169) para 25 opening words and para 25(3)",
    effective=KYC2025,
    inputs=(
        Var("savings_balance", "amount"),
        Var("term_balance", "amount"),
        Var("cdd_done", "bool"),
    ),
    outputs=("ceased",),
    readings={"aggregate_of_all_deposit_accounts": _otp_balance_all_deposits},
    probes=_otp_balance_probes,
    valid=_amounts_nonneg("savings_balance", "term_balance"),
    marks={"savings_balance": (ONE_LAKH,), "term_balance": (ONE_LAKH,)},
    edges=("savings_balance", "term_balance"),
    provisos={
        "aggregate balance of all the deposit accounts": "savings_balance + term_balance",
        "until it completes the CDD as mentioned at (6)": "cdd_done",
        "opened using Aadhaar OTP based e-KYC, in non-face-to-face mode": "no input; assumed true of every account checked",
    },
    omitted=(
        "'shall not exceed Rupees One Lakh' as a bar on accepting deposits: no input for a new deposit; "
        "only the cessation consequence is encoded",
        "resuming operations once CDD is complete ('until'): not required as an output here, since other "
        "conditions (e.g. para 25(6)-(7)) may also stop the account",
    ),
    notes="Exceeds means strictly more than Rs 1,00,000. Below the cap, or after CDD, ceasing is not constrained.",
)


# ---------------------------------------------------------------------------
# otp-credit-cap: kyc2025 para 25(4)
# ---------------------------------------------------------------------------

TWO_LAKH = Decimal("200000")


def _otp_credit(x: dict[str, Any]) -> dict:
    if x["fy_credits"] + x["credit"] > TWO_LAKH:
        return {"accepted": exactly(False)}
    return {"accepted": ANYTHING}


def _otp_credit_probes() -> list[dict]:
    pairs = [
        ("0", "0.01"),
        ("0", "200000"),
        ("0", "200000.01"),
        ("150000", "50000"),
        ("150000", "50000.01"),
        ("199999.99", "0.01"),
        ("199999.99", "0.02"),
        ("200000", "0.01"),
        ("250000", "1"),
        ("100000", "99999.99"),
    ]
    return [{"fy_credits": Decimal(f), "credit": Decimal(c)} for f, c in pairs]


OTP_CREDIT_CAP = Rule(
    id="otp-credit-cap",
    record="KYC-otp-credits",
    cite="kyc2025 (RBI/DOR/2025-26/169) para 25 opening words and para 25(4)",
    effective=KYC2025,
    inputs=(Var("fy_credits", "amount"), Var("credit", "amount")),
    outputs=("accepted",),
    readings={"aggregate_including_new_credit": _otp_credit},
    probes=_otp_credit_probes,
    valid=lambda x: x["fy_credits"] >= 0 and x["credit"] > 0,
    marks={"fy_credits": (TWO_LAKH,), "credit": (TWO_LAKH,)},
    edges=("fy_credits", "credit"),
    provisos={
        "aggregate of all credits in a financial year, in all the deposit accounts taken together": "fy_credits + credit",
        "opened using Aadhaar OTP based e-KYC, in non-face-to-face mode": "no input; assumed true",
    },
    notes="A credit that would take the year's aggregate above Rs 2,00,000 must be refused; at exactly "
    "Rs 2,00,000 it may be accepted. Accepting is never required by this text.",
)


# ---------------------------------------------------------------------------
# otp-one-year: kyc2025 para 25(6)-(7)
# ---------------------------------------------------------------------------


def _otp_year(counting: str):
    def reading(x: dict[str, Any]) -> dict:
        out = {"close": ANYTHING, "debits_allowed": ANYTHING}
        lapsed = x["check_date"] >= first_day_after(x["opened_date"], 1, counting)
        if lapsed and not x["cdd_done"]:
            if x["account"] == "deposit":
                out["close"] = exactly(True)
            else:
                out["debits_allowed"] = exactly(False)
        return out

    return reading


def _otp_year_probes() -> list[dict]:
    starts = [date(2025, 1, 10), date(2024, 2, 29), date(2023, 3, 1), date(2025, 12, 31), date(2025, 11, 28)]
    return [
        {"account": acc, "opened_date": o, "check_date": c, "cdd_done": cdd}
        for o, c in _date_probes(starts, (1,))
        for acc in ("deposit", "borrowal")
        for cdd in (False, True)
    ]


OTP_ONE_YEAR = Rule(
    id="otp-one-year",
    record="KYC-otp-one-year",
    cite="kyc2025 (RBI/DOR/2025-26/169) para 25(6) and 25(7)(a)-(b)",
    effective=KYC2025,
    inputs=(
        Var("account", "enum", ("deposit", "borrowal")),
        Var("opened_date", "date"),
        Var("check_date", "date"),
        Var("cdd_done", "bool"),
    ),
    outputs=("close", "debits_allowed"),
    readings={
        "year_counts_opening_day": _otp_year("start_counted"),
        "year_excludes_opening_day": _otp_year("start_excluded"),
    },
    probes=_otp_year_probes,
    valid=lambda x: x["check_date"] >= x["opened_date"],
    edges=("opened_date->check_date",),
    provisos={
        "unless it carries out identification as per paragraph 23 or as per paragraphs 26 and 27": "cdd_done",
        "in respect of deposit accounts / borrowal accounts": "account",
        "follow the process in its entirety, including fresh Aadhaar OTP authentication": "no input; cdd_done taken as a complete CDD",
        "within a year": "cdd_done does not say when CDD was done; CDD done late is treated as done",
    },
    omitted=(
        "para 25(6) bar on other operations of a borrowal account after one year (e.g. credits): no output for it",
    ),
)


# ---------------------------------------------------------------------------
# small-account-limits: kyc2025 para 28(1)-(3), (iv), (ix) proviso
# ---------------------------------------------------------------------------

SMALL_FY_CREDITS = Decimal("100000")
SMALL_MONTH_WITHDRAWALS = Decimal("10000")
SMALL_BALANCE = Decimal("50000")


def _small_limits(x: dict[str, Any]) -> dict:
    amount = x["amount"]
    if x["txn"] == "credit":
        if x["fy_credits"] + amount > SMALL_FY_CREDITS:
            return {"allowed": exactly(False)}
        if not x["govt_credit"] and x["balance"] + amount > SMALL_BALANCE:
            return {"allowed": exactly(False)}
        return {"allowed": ANYTHING}
    if x["month_withdrawals"] + amount > SMALL_MONTH_WITHDRAWALS:
        return {"allowed": exactly(False)}
    return {"allowed": ANYTHING}


def _small_limits_probes() -> list[dict]:
    d = Decimal
    probes: list[dict] = []
    # credits: (fy_credits, amount, balance)
    credit_cases = [
        ("90000", "10000", "40000"),  # both limits reached exactly
        ("90000", "10000.01", "30000"),  # annual cap crossed
        ("100000", "0.01", "0"),
        ("99999.99", "0.01", "0"),
        ("50000", "10000", "40000"),  # balance reaches 50,000 exactly
        ("50000", "10000.01", "40000"),  # balance crossed by the credit
        ("50000", "10000", "40000.01"),
        ("40000", "60000", "0"),  # one credit over the balance cap, within annual cap
        ("40000", "60000.01", "0"),  # over both
        ("95000", "5000", "60000"),  # balance already above cap (earlier govt credits)
        ("10000", "1000", "49000"),
        ("10000", "1000", "49000.01"),
    ]
    for fy, amt, bal in credit_cases:
        for govt in (False, True):
            probes.append({
                "txn": "credit", "amount": d(amt), "fy_credits": d(fy),
                "month_withdrawals": d("0"), "balance": d(bal), "govt_credit": govt,
            })
    # withdrawals: (month_withdrawals, amount), with limits on credits/balance kept or breached
    withdrawal_cases = [
        ("0", "10000"), ("0", "10000.01"), ("5000", "5000"), ("5000", "5000.01"),
        ("9999.99", "0.01"), ("10000", "0.01"), ("2000", "1000"),
    ]
    for mw, amt in withdrawal_cases:
        for fy, bal in (("20000", "30000"), ("150000", "70000")):
            probes.append({
                "txn": "withdrawal", "amount": d(amt), "fy_credits": d(fy),
                "month_withdrawals": d(mw), "balance": d(bal), "govt_credit": False,
            })
    return probes


SMALL_ACCOUNT_LIMITS = Rule(
    id="small-account-limits",
    record="KYC-small-account-limits",
    cite="kyc2025 (RBI/DOR/2025-26/169) para 28(1), 28(2), 28(3) with proviso, 28(iv), and proviso to 28(ix)",
    effective=KYC2025,
    inputs=(
        Var("txn", "enum", ("credit", "withdrawal")),
        Var("amount", "amount"),
        Var("fy_credits", "amount"),
        Var("month_withdrawals", "amount"),
        Var("balance", "amount"),
        Var("govt_credit", "bool"),
    ),
    outputs=("allowed",),
    readings={"limits_checked_before_transaction": _small_limits},
    probes=_small_limits_probes,
    valid=lambda x: (
        x["amount"] > 0
        and x["fy_credits"] >= 0
        and x["month_withdrawals"] >= 0
        and x["balance"] >= 0
        and not (x["txn"] == "withdrawal" and x["govt_credit"])
    ),
    marks={
        "amount": (SMALL_MONTH_WITHDRAWALS, SMALL_BALANCE, SMALL_FY_CREDITS),
        "fy_credits": (SMALL_FY_CREDITS,),
        "month_withdrawals": (SMALL_MONTH_WITHDRAWALS,),
        "balance": (SMALL_BALANCE,),
    },
    edges=("amount", "fy_credits", "month_withdrawals", "balance"),
    provisos={
        "shall not consider this limit on balance when making deposits through Government grants, "
        "welfare benefits and payment against procurements": "govt_credit (lifts the balance limit only)",
        "aggregate of all credits in a financial year": "fy_credits + amount",
        "aggregate of all withdrawals and transfers in a month": "month_withdrawals + amount",
        "balance at any point of time": "balance + amount, for credits",
        "may allow withdrawals within the limit ... where the limits thereof have not been breached": "permissive; "
        "withdrawals are constrained only by the monthly limit",
    },
    omitted=(
        "28(ix) bar on foreign remittances: no input says whether a credit is a foreign remittance",
        "a reading that leaves earlier Government credits out of 'balance' for later credits: the input "
        "gives only the total balance",
        "withdrawal larger than the balance: the text sets no rule on it",
    ),
)


# ---------------------------------------------------------------------------
# small-account-period: kyc2025 para 28(v)-(vii)
# ---------------------------------------------------------------------------

RELAXATION_WINDOW = (date(2020, 4, 1), date(2020, 6, 30))


def _small_period(counting: str):
    def reading(x: dict[str, Any]) -> dict:
        opened, check = x["opened_date"], x["check_date"]
        if RELAXATION_WINDOW[0] <= check <= RELAXATION_WINDOW[1]:
            return {"operational": exactly(True)}
        if check < first_day_after(opened, 1, counting):
            return {"operational": exactly(True)}
        if check < first_day_after(opened, 2, counting) and x["ovd_applied"]:
            return {"operational": ANYTHING}  # the bank "can extend"
        return {"operational": exactly(False)}

    return reading


def _small_period_probes() -> list[dict]:
    starts = [date(2025, 1, 10), date(2024, 2, 29), date(2023, 3, 1), date(2019, 5, 15), date(2018, 1, 1)]
    window = [date(2020, 3, 31), date(2020, 4, 1), date(2020, 6, 30), date(2020, 7, 1)]
    return [
        {"opened_date": o, "check_date": c, "ovd_applied": ovd}
        for o, c in _date_probes(starts, (1, 2), window)
        for ovd in (False, True)
    ]


SMALL_ACCOUNT_PERIOD = Rule(
    id="small-account-period",
    record="KYC-small-account-period",
    cite="kyc2025 (RBI/DOR/2025-26/169) para 28(v), 28(vi), 28(vii)",
    effective=KYC2025,
    inputs=(Var("opened_date", "date"), Var("check_date", "date"), Var("ovd_applied", "bool")),
    outputs=("operational",),
    readings={
        "months_count_opening_day": _small_period("start_counted"),
        "months_exclude_opening_day": _small_period("start_excluded"),
    },
    probes=_small_period_probes,
    valid=lambda x: x["check_date"] >= x["opened_date"],
    edges=("opened_date->check_date",),
    provisos={
        "provided the account holder applies and furnishes evidence of having applied for any of the OVDs "
        "during the first 12 months": "ovd_applied",
        "which the bank can extend for a further period of 12 months": "discretionary: operational unconstrained "
        "in months 13-24 when ovd_applied",
        "between April 1, 2020, and June 30, 2020": "check_date inside that window (inclusive)",
        "and such other periods as the Central Government may notify": "no input; no such period is given",
    },
    omitted=(
        "28(vi) review of the relaxation provisions after 24 months: a review, not an outcome for an account",
    ),
)


# ---------------------------------------------------------------------------
# low-risk-grace: kyc2025, periodic updation of KYC, sub-paras (1)-(2)
# ---------------------------------------------------------------------------

GRACE_FLOOR = date(2026, 6, 30)


def _grace_last_day(due: date, counting: str) -> date:
    return max(first_day_after(due, 1, counting) - DAY, GRACE_FLOOR)


def _grace_window(counting: str):
    def reading(x: dict[str, Any]) -> dict:
        due, check = x["kyc_due_date"], x["check_date"]
        if (
            x["risk"] == "low"
            and not x["kyc_updated"]
            and due <= check <= _grace_last_day(due, counting)
        ):
            return {"transactions_allowed": exactly(True)}
        return {"transactions_allowed": ANYTHING}

    return reading


def _grace_unbounded(x: dict[str, Any]) -> dict:
    # "shall allow all transactions" read as unqualified; the deadline governs
    # only "ensure the updation of KYC".
    if x["risk"] == "low" and not x["kyc_updated"] and x["check_date"] >= x["kyc_due_date"]:
        return {"transactions_allowed": exactly(True)}
    return {"transactions_allowed": ANYTHING}


def _grace_probes() -> list[dict]:
    dues = [date(2024, 3, 15), date(2025, 6, 30), date(2025, 7, 1), date(2025, 9, 10), date(2028, 2, 29)]
    probes: list[dict] = []
    for due in dues:
        checks = {due - DAY, due, due + DAY, GRACE_FLOOR - DAY, GRACE_FLOOR, GRACE_FLOOR + DAY}
        for c in COUNTINGS:
            last = _grace_last_day(due, c)
            checks |= {last - DAY, last, last + DAY}
        for check in sorted(checks):
            for risk in ("low", "medium", "high"):
                for updated in (False, True):
                    x = {"risk": risk, "kyc_due_date": due, "check_date": check, "kyc_updated": updated}
                    if _grace_valid(x):
                        probes.append(x)
    return probes


def _grace_valid(x: dict[str, Any]) -> bool:
    # KYC cannot have been updated "since it fell due" before it falls due.
    return not (x["kyc_updated"] and x["check_date"] < x["kyc_due_date"])


LOW_RISK_GRACE = Rule(
    id="low-risk-grace",
    record="KYC-low-risk-grace",
    cite="kyc2025 (RBI/DOR/2025-26/169), periodic updation of KYC, sub-paras (1) and (2)",
    effective=KYC2025,
    inputs=(
        Var("risk", "enum", ("low", "medium", "high")),
        Var("kyc_due_date", "date"),
        Var("check_date", "date"),
        Var("kyc_updated", "bool"),
    ),
    outputs=("transactions_allowed",),
    readings={
        "grace_year_counts_due_day": _grace_window("start_counted"),
        "grace_year_excludes_due_day": _grace_window("start_excluded"),
        "allow_all_transactions_unbounded": _grace_unbounded,
    },
    probes=_grace_probes,
    valid=_grace_valid,
    edges=("kyc_due_date->check_date",),
    provisos={
        "an individual customer who is categorised as low-risk": "risk == 'low' (individual assumed by the interface)",
        "within one year of its falling due or up to June 30, 2026, whichever is later": "kyc_due_date, check_date",
        "This shall also apply to low-risk individual customers for whom periodic updation of KYC has already "
        "fallen due": "covered: no lower bound on kyc_due_date",
        "The bank shall subject accounts of such customers to regular monitoring": "no input or output",
    },
    omitted=(
        "sub-para (1) updation intervals (2/8/10 years): they fix kyc_due_date, which is an input here",
        "what happens after the grace ends: the text does not say, so it is left unconstrained",
    ),
)


VERSIONS: dict[str, list[Rule]] = {
    "otp-balance-cap": [OTP_BALANCE_CAP],
    "otp-credit-cap": [OTP_CREDIT_CAP],
    "otp-one-year": [OTP_ONE_YEAR],
    "small-account-limits": [SMALL_ACCOUNT_LIMITS],
    "small-account-period": [SMALL_ACCOUNT_PERIOD],
    "low-risk-grace": [LOW_RISK_GRACE],
}
