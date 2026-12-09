"""Blind encodings of RBI credit-card and KYC rules (see TASK.md, NOTES.md).

VERSIONS maps each rule id in interface.json to its versions in date order.
Each version's readings map inputs to {output: Allowed}; a rule is broken
only when every reading is broken (rulekit.Rule.breaks_every_reading).
"""

from __future__ import annotations

import calendar
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from itertools import product
from typing import Any

from rulekit import ANYTHING, Rule, Var, at_least, at_most, exactly, one_of

D = Decimal
ZERO = D("0")
CENT = D("0.01")

CC2022 = "2022-07-01"
CC2022_FAQ = "2022-10-01"
CC2024 = "2024-03-07"
CC2025 = "2025-11-28"
KYC2018 = "2018-07-12"
KYC2023 = "2023-10-17"
KYC2024 = "2024-11-06"
KYC2025 = "2025-11-28"


# ---------------------------------------------------------------- helpers

def add_months(d: date, n: int = 1) -> date:
    """Same day number n months later, clamped to the month's last day."""
    m0 = d.month - 1 + n
    y, m = d.year + m0 // 12, m0 % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def add_years(d: date, n: int = 1) -> date:
    try:
        return d.replace(year=d.year + n)
    except ValueError:  # 29 February
        return d.replace(year=d.year + n, day=28)


def free(*outputs: str) -> dict:
    return {o: ANYTHING for o in outputs}


def dedupe(xs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen, out = set(), []
    for x in xs:
        key = tuple(sorted(x.items()))
        if key not in seen:
            seen.add(key)
            out.append(x)
    return out


def grid(valid, **axes) -> list[dict[str, Any]]:
    names = list(axes)
    out = []
    for combo in product(*(axes[n] for n in names)):
        x = dict(zip(names, combo))
        if valid(x):
            out.append(x)
    return dedupe(out)


def days_between(a: date, b: date) -> int:
    return (b - a).days


# ======================================================== card-activation
# CC-06a-vi: OTP consent after 30 days un-activated; close within 7 working
# days of seeking it if no consent, at no cost; renewed/replaced cards only
# once all dues are paid.

CA_INPUTS = (
    Var("days_since_issue", "int"),
    Var("activated", "bool"),
    Var("consent_sought", "bool"),
    Var("consent", "bool"),
    Var("working_days_since_sought", "int"),
    Var("renewed", "bool"),
    Var("dues", "amount"),
)


def _ca(seek_when_over: int, close_from: int):
    def reading(x):
        out = free("seek_consent", "close", "closure_charge")
        if x["activated"]:
            return out
        if not x["consent_sought"]:
            if x["days_since_issue"] > seek_when_over:
                out["seek_consent"] = exactly(True)
            return out
        if x["consent"]:
            return out
        # inactivated card, consent sought, none received: closure at no cost
        out["closure_charge"] = at_most(ZERO)
        if x["renewed"] and x["dues"] > 0:
            return out  # closure subject to payment of all dues
        if x["working_days_since_sought"] >= close_from:
            out["close"] = exactly(True)
        return out

    return reading


def ca_valid(x):
    if x["days_since_issue"] < 0 or x["working_days_since_sought"] < 0 or x["dues"] < 0:
        return False
    if not x["consent_sought"] and (x["consent"] or x["working_days_since_sought"] != 0):
        return False
    return x["working_days_since_sought"] <= x["days_since_issue"]


def ca_probes():
    return grid(
        ca_valid,
        days_since_issue=[0, 29, 30, 31, 45],
        activated=[False, True],
        consent_sought=[False, True],
        consent=[False, True],
        working_days_since_sought=[0, 5, 6, 7, 8],
        renewed=[False, True],
        dues=[ZERO, D("0.01"), D("2500")],
    )


CARD_ACTIVATION = [
    Rule(
        id="card-activation",
        record="CC-06a-vi",
        cite="cc2022 para 6(a)(vi); same text cc2024 6(a)(vi) and cc2025 cl. (6) (customer acquisition)",
        effective=CC2022,
        inputs=CA_INPUTS,
        outputs=("seek_consent", "close", "closure_charge"),
        readings={
            "difference: seek once days_since_issue > 30; close by the 7th working day after seeking": _ca(30, 7),
            "inclusive: issue day / day sought counted as day 1 (seek at 30, close by working day 6)": _ca(29, 6),
        },
        probes=ca_probes,
        valid=ca_valid,
        marks={"days_since_issue": (29, 30, 31), "working_days_since_sought": (6, 7, 8), "dues": (ZERO,)},
        provisos={
            "not been activated by the customer": "activated",
            "if no consent is received": "consent",
            "within seven working days from date of seeking confirmation": "working_days_since_sought",
            "without any cost to the customer": "closure_charge",
            "renewed or replaced card ... subject to payment of all dues": "renewed, dues",
            "cc2025 Explanation: PIN generation, IVR etc. count as activation": "folded into activated",
        },
        omitted=(
            "Whether closing earlier than the deadline, or closing after consent is given, is barred: the text does not say; left unconstrained.",
        ),
    )
]


# ===================================================== unsolicited-penalty
# CC-06a-iv: reverse the charges forthwith and pay twice the charges reversed.

def up_reading(x):
    c = x["charges"]
    return {"reversed": at_least(c), "penalty": at_least(2 * c)}


def up_valid(x):
    return x["charges"] >= 0


def up_probes():
    return [{"charges": v} for v in (ZERO, D("0.01"), D("1"), D("499.99"), D("500"), D("1234.56"))]


UNSOLICITED_PENALTY = [
    Rule(
        id="unsolicited-penalty",
        record="CC-06a-iv",
        cite="cc2022 para 6(a)(iv); same text cc2024 6(a)(iv) and cc2025 cl. (4)",
        effective=CC2022,
        inputs=(Var("charges", "amount"),),
        outputs=("penalty", "reversed"),
        readings={"reverse all charges; penalty at least twice the charges": up_reading},
        probes=up_probes,
        valid=up_valid,
        provisos={
            "issued/upgraded and activated without explicit consent and billed": "premise of the input 'charges'",
            "forthwith": "no timing input",
        },
        omitted=("Ombudsman compensation (amount determined by the Ombudsman, not computable).",),
    )
]


# ====================================================== over-limit-consent
# CC-06b-v: credit limit not breached without the cardholder's explicit consent.

def ol_reading(x):
    if x["projected_balance"] > x["credit_limit"] and not x["consent"]:
        return {"posted": exactly(False)}
    return {"posted": ANYTHING}


def ol_valid(x):
    return x["credit_limit"] >= 0


def ol_probes():
    out = []
    for limit in (ZERO, D("10000")):
        for delta in (D("-0.01"), ZERO, D("0.01"), D("5000")):
            for consent in (False, True):
                out.append({"projected_balance": limit + delta, "credit_limit": limit, "consent": consent})
    return dedupe(out)


OVER_LIMIT_CONSENT = [
    Rule(
        id="over-limit-consent",
        record="CC-06b-v",
        cite="cc2022 para 6(b)(v); same text cc2024 6(b)(v); cc2025 cl. (5) with Explanation (prior explicit consent)",
        effective=CC2022,
        inputs=(Var("projected_balance", "amount"), Var("credit_limit", "amount"), Var("consent", "bool")),
        outputs=("posted",),
        readings={"breach = balance strictly above the limit; needs consent given": ol_reading},
        probes=ol_probes,
        valid=ol_valid,
        marks={"projected_balance - credit_limit": (D("-0.01"), ZERO, D("0.01"))},
        provisos={
            "without seeking explicit consent": "consent (read as consent obtained; cc2025 confirms)",
            "cc2025: option to enable/disable overlimit; no overlimit charges without consent": "no input",
        },
        omitted=("Overlimit charges (cc2025 Explanation): no output for them.",),
    )
]


# ========================================================= closure-penalty
# CC-08a: close within 7 working days; Rs 500 per (calendar) day of delay,
# provided nothing is outstanding.

def _weekend_layouts(d: int, we: int) -> list[list[bool]]:
    """Weekend flags for days 1..d, for each weekday of day 1 that gives `we`
    Saturdays/Sundays among them."""
    layouts = []
    for start in range(7):
        flags = [((start + i) % 7) >= 5 for i in range(d)]
        if sum(flags) == we:
            layouts.append(flags)
    return layouts


def _working(x) -> int:
    return x["elapsed_days"] - x["weekend_days"] - x["holiday_days"]


def _working_delay(x) -> int:
    return max(0, _working(x) - 7)


def _calendar_delay(x) -> int:
    """Fewest calendar days after the 7th working day consistent with the
    counts: holidays placed as early as possible, every possible weekday
    of the first day tried."""
    d, we, hol = x["elapsed_days"], x["weekend_days"], x["holiday_days"]
    best = None
    for flags in _weekend_layouts(d, we):
        left, seen, k = hol, 0, None
        for i, weekend in enumerate(flags):
            if weekend:
                continue
            if left > 0:
                left -= 1
                continue
            seen += 1
            if seen == 7:
                k = i + 1
                break
        delay = 0 if k is None else d - k
        best = delay if best is None else min(best, delay)
    return best or 0


def _cp(delay_fn):
    def reading(x):
        if x["outstanding"] > 0:
            return {"penalty": ANYTHING}
        return {"penalty": at_least(D(500) * delay_fn(x))}

    return reading


def cp_valid(x):
    d, we, hol = x["elapsed_days"], x["weekend_days"], x["holiday_days"]
    if d < 0 or we < 0 or hol < 0 or x["outstanding"] < 0:
        return False
    if hol > d - we:
        return False
    return bool(_weekend_layouts(d, we))


def cp_probes():
    out = []
    for d in range(0, 25):
        for start in range(7):
            we = sum(1 for i in range(d) if (start + i) % 7 >= 5)
            for hol in (0, 1, 2):
                if hol > d - we:
                    continue
                for o in (ZERO, D("0.01")):
                    out.append({"elapsed_days": d, "weekend_days": we, "holiday_days": hol, "outstanding": o})
    return dedupe(out)


CP_INPUTS = (
    Var("elapsed_days", "int"),
    Var("weekend_days", "int"),
    Var("holiday_days", "int"),
    Var("outstanding", "amount"),
)
CP_PROVISOS = {
    "seven working days": "elapsed_days - weekend_days - holiday_days",
    "provided there is no outstanding in the account": "outstanding",
    "subject to payment of all dues": "outstanding",
}

CLOSURE_PENALTY = [
    Rule(
        id="closure-penalty",
        record="CC-08a",
        cite="cc2022 para 8(a) ('Rs 500 per day of delay')",
        effective=CC2022,
        until="2024-03-06",
        inputs=CP_INPUTS,
        outputs=("penalty",),
        readings={
            "day of delay = working day after the 7th working day": _cp(_working_delay),
            "day of delay = calendar day after the 7th working day": _cp(_calendar_delay),
        },
        probes=cp_probes,
        valid=cp_valid,
        marks={"working days": (6, 7, 8), "outstanding": (ZERO,)},
        provisos=CP_PROVISOS,
        omitted=("Notification of closure, channels for requests: no outputs.",),
    ),
    Rule(
        id="closure-penalty",
        record="CC-08a",
        cite="cc2024 para 8(a) ('Rs 500 per calendar day of delay'); same text cc2025 para 19",
        effective=CC2024,
        inputs=CP_INPUTS,
        outputs=("penalty",),
        readings={"day of delay = calendar day after the 7th working day": _cp(_calendar_delay)},
        probes=cp_probes,
        valid=cp_valid,
        marks={"working days": (6, 7, 8), "outstanding": (ZERO,)},
        provisos={
            **CP_PROVISOS,
            "cc2025 Explanation: exclude days taken by cardholder to clear dues": "no input (dues history)",
        },
        omitted=("Notification of closure, CIC reporting: no outputs.",),
    ),
]


# ========================================================= dormant-closure
# CC-08b: card unused > 1 year: intimate; no reply within 30 days: close,
# subject to payment of all dues.

def _dormant_anniversary(last_used: date, on: date) -> bool:
    return on > add_years(last_used, 1)


def _dormant_365(last_used: date, on: date) -> bool:
    return days_between(last_used, on) > 365


def _dc(dormant, window_last_day: int):
    def reading(x):
        out = free("intimate", "close")
        lu, check = x["last_used"], x["check_date"]
        intimated = x["intimated"]
        intim_date = check - timedelta(days=x["days_since_intimation"])
        good_intimation = intimated and dormant(lu, intim_date)
        if dormant(lu, check) and not good_intimation:
            out["intimate"] = exactly(True)
        if x["reply"]:
            return out  # content of the reply unknown
        if not good_intimation:
            out["close"] = exactly(False)  # closure only after intimating a dormant card
        elif x["days_since_intimation"] <= window_last_day:
            out["close"] = exactly(False)  # still within the 30 days for a reply
        elif x["dues"] <= 0:
            out["close"] = exactly(True)
        return out

    return reading


def dc_valid(x):
    if x["check_date"] < x["last_used"]:
        return False
    if x["days_since_intimation"] < 0 or x["dues"] < 0:
        return False
    if not x["intimated"] and (x["days_since_intimation"] != 0 or x["reply"]):
        return False
    return True


def dc_probes():
    out = []
    for lu in (date(2023, 3, 1), date(2022, 6, 15)):
        anniv = add_years(lu, 1)
        for off in (-2, -1, 0, 1, 2, 30, 31, 32, 90):
            check = anniv + timedelta(days=off)
            for intimated, ds in ((False, 0), (True, 0), (True, 29), (True, 30), (True, 31), (True, 45)):
                for reply in (False, True):
                    for dues in (ZERO, D("100")):
                        x = {
                            "last_used": lu,
                            "check_date": check,
                            "intimated": intimated,
                            "days_since_intimation": ds,
                            "reply": reply,
                            "dues": dues,
                        }
                        if dc_valid(x):
                            out.append(x)
    return dedupe(out)


DORMANT_CLOSURE = [
    Rule(
        id="dormant-closure",
        record="CC-08b",
        cite="cc2022 para 8(b); same text cc2024 8(b) and cc2025 para 20",
        effective=CC2022,
        inputs=(
            Var("last_used", "date"),
            Var("check_date", "date"),
            Var("intimated", "bool"),
            Var("days_since_intimation", "int"),
            Var("reply", "bool"),
            Var("dues", "amount"),
        ),
        outputs=("intimate", "close"),
        readings={
            "year = anniversary; reply window ends day 30 (difference)": _dc(_dormant_anniversary, 30),
            "year = anniversary; reply window ends day 29 (intimation day is day 1)": _dc(_dormant_anniversary, 29),
            "year = 365 days; reply window ends day 30 (difference)": _dc(_dormant_365, 30),
            "year = 365 days; reply window ends day 29 (intimation day is day 1)": _dc(_dormant_365, 29),
        },
        probes=dc_probes,
        valid=dc_valid,
        marks={"days_since_intimation": (29, 30, 31), "days unused": (365, 366)},
        provisos={
            "not been used for a period of more than one year": "last_used, check_date",
            "after intimating the cardholder": "intimated",
            "if no reply is received ... within 30 days": "reply, days_since_intimation",
            "subject to payment of all dues": "dues",
            "cc2025 Explanation: what counts as use": "folded into last_used",
        },
        omitted=("CIC update within 30 days of closure: no output.",),
    )
]


# ======================================================= no-capitalisation
# CC-09b-ii: unpaid charges/levies/taxes not capitalised for interest.

def nc_reading(x):
    if x["balance"] <= 0:
        return {"interest": at_most(ZERO)}  # anything charged could only be on the charges
    return {"interest": ANYTHING}


def nc_valid(x):
    return x["balance"] >= 0 and x["unpaid_charges"] >= 0


def nc_probes():
    return grid(nc_valid, balance=[ZERO, D("0.01"), D("10000")], unpaid_charges=[ZERO, D("0.01"), D("250")])


NO_CAPITALISATION = [
    Rule(
        id="no-capitalisation",
        record="CC-09b-ii",
        cite="cc2022 para 9(b)(ii), in force from 2022-10-01 per RBI FAQ Q7; same cc2024 9(b)(ii); cc2025 para 23(2)",
        effective=CC2022_FAQ,
        inputs=(Var("balance", "amount"), Var("unpaid_charges", "amount")),
        outputs=("interest",),
        readings={"interest base excludes unpaid charges/levies/taxes": nc_reading},
        probes=nc_probes,
        valid=nc_valid,
        invariant_to=("unpaid_charges",),
        invariant_outputs=("interest",),
        provisos={"rate of interest": "no input; only the base is checked"},
        omitted=(
            "No negative amortisation / minimum amount due: no input.",
            "cc2025 'or any other charges' on unpaid charges: no output for other charges.",
        ),
    )
]


# ============================================================= late-charge
# CC-09b-v: late charges only when past due more than 3 days, counted from
# the due date, and only on the amount outstanding after the due date.

def _lc(last_free_dpd: int):
    def reading(x):
        if x["days_past_due"] <= last_free_dpd or x["outstanding"] <= 0:
            return {"charge": at_most(ZERO)}
        return {"charge": ANYTHING}

    return reading


def lc_valid(x):
    return ZERO <= x["outstanding"] <= x["total_due"]


def lc_probes():
    return grid(
        lc_valid,
        days_past_due=[0, 1, 2, 3, 4, 5, 30],
        outstanding=[ZERO, D("0.01"), D("5000")],
        total_due=[D("5000"), D("20000")],
    )


LATE_CHARGE = [
    Rule(
        id="late-charge",
        record="CC-09b-v",
        cite="cc2022 para 9(b)(v); same requirement cc2024 9(b)(v) and cc2025 para 23(5)",
        effective=CC2022,
        inputs=(Var("days_past_due", "int"), Var("outstanding", "amount"), Var("total_due", "amount")),
        outputs=("charge",),
        readings={
            "difference: charge allowed from 4 days past due": _lc(3),
            "due date counted as day 1: charge allowed from 3 days past due": _lc(2),
        },
        probes=lc_probes,
        valid=lc_valid,
        invariant_to=("total_due",),
        invariant_outputs=("charge",),
        marks={"days_past_due": (2, 3, 4), "outstanding": (ZERO,)},
        provisos={"rate/quantum of the late charge": "no input; only timing and base are checked"},
        omitted=(
            "Reporting 'past due' to CICs: no output.",
            "2027-04-01 secondary amendment of para 23(5): as reported it states the same requirement, so no new version.",
        ),
    )
]


# =========================================================== interest-base
# CC-09b-vi (from cc2024): interest only on outstanding adjusted for
# payments/refunds/reversed transactions.

def ib_reading(x):
    base = x["outstanding"] - x["payments"] - x["refunds"] - x["reversals"]
    if base < 0:
        base = ZERO
    cap = (base * x["rate_pct"] / 100).quantize(CENT, rounding=ROUND_HALF_UP)
    return {"interest": at_most(cap)}


def ib_valid(x):
    return all(x[k] >= 0 for k in ("outstanding", "payments", "refunds", "reversals", "rate_pct"))


def ib_probes():
    return grid(
        ib_valid,
        outstanding=[ZERO, D("10000")],
        payments=[ZERO, D("4000"), D("12000")],
        refunds=[ZERO, D("500")],
        reversals=[ZERO, D("300")],
        rate_pct=[ZERO, D("2"), D("3.5")],
    )


INTEREST_BASE = [
    Rule(
        id="interest-base",
        record="CC-09b-vi",
        cite="cc2024 para 9(b)(vi) (no such text in cc2022); same cc2025 para 23(6)",
        effective=CC2024,
        inputs=(
            Var("outstanding", "amount"),
            Var("payments", "amount"),
            Var("refunds", "amount"),
            Var("reversals", "amount"),
            Var("rate_pct", "pct"),
        ),
        outputs=("interest",),
        readings={"interest <= rate x max(0, outstanding - payments - refunds - reversals), to the paisa": ib_reading},
        probes=ib_probes,
        valid=ib_valid,
        provisos={"cc2025: adjusted 'as and when credited' (day-wise)": "no input for credit dates"},
    )
]


# ==================================================== charge-change-notice
# CC-09b-vii: changes in charges only prospectively, with at least one
# month's prior notice.

def _ccn(earliest):
    def reading(x):
        t = x["txn_date"]
        if t >= x["change_date"] and t >= earliest(x["notice_date"]):
            return {"new_charge": ANYTHING}
        return {"new_charge": exactly(False)}

    return reading


def ccn_valid(x):
    return True


def ccn_probes():
    out = []
    for notice in (date(2024, 1, 31), date(2024, 3, 15)):
        m1, d30 = add_months(notice, 1), notice + timedelta(days=30)
        changes = {notice + timedelta(days=20), m1 - timedelta(days=1), m1, d30, d30 + timedelta(days=1),
                   m1 + timedelta(days=1)}
        for change in changes:
            txns = {change - timedelta(days=1), change, change + timedelta(days=1), notice - timedelta(days=1),
                    m1 - timedelta(days=1), m1, m1 + timedelta(days=1), d30 - timedelta(days=1), d30,
                    d30 + timedelta(days=1)}
            for t in txns:
                out.append({"notice_date": notice, "change_date": change, "txn_date": t})
    return dedupe(out)


CHARGE_CHANGE_NOTICE = [
    Rule(
        id="charge-change-notice",
        record="CC-09b-vii",
        cite="cc2022 para 9(b)(vi); same text cc2024 9(b)(vii) and cc2025 para 23(7)",
        effective=CC2022,
        inputs=(Var("notice_date", "date"), Var("change_date", "date"), Var("txn_date", "date")),
        outputs=("new_charge",),
        readings={
            "one month = same day next calendar month": _ccn(lambda n: add_months(n, 1)),
            "one month = 30 days": _ccn(lambda n: n + timedelta(days=30)),
        },
        probes=ccn_probes,
        valid=ccn_valid,
        provisos={
            "prospective effect": "txn_date >= change_date",
            "prior notice of at least one month": "notice_date",
            "change to the cardholder's disadvantage (surrender without charge)": "no input",
        },
        omitted=("Surrender of card without extra charge on adverse change: no input/output.",),
    )
]


# ==================================================== interest-free-period
# CC-10a: at least one fortnight to pay before interest starts.

def ifp_reading(x):
    return {"due_date": at_least(x["statement_date"] + timedelta(days=14))}


def ifp_probes():
    return [{"statement_date": d} for d in (date(2024, 2, 15), date(2024, 2, 29), date(2024, 12, 25), date(2025, 11, 28))]


INTEREST_FREE_PERIOD = [
    Rule(
        id="interest-free-period",
        record="CC-10a",
        cite="cc2022 para 10(a); same text cc2024 10(a) and cc2025 para 24",
        effective=CC2022,
        inputs=(Var("statement_date", "date"),),
        outputs=("due_date",),
        readings={"due date at least 14 days after the statement is sent": ifp_reading},
        probes=ifp_probes,
        marks={"due_date - statement_date": (13, 14)},
        provisos={"sufficient number of days ... before interest starts": "due_date (interest starts after it)",
                  "receipt of the statement": "no input; counted from sending"},
    )
]


# ============================================================ bill-dispute
# CC-10b: explanation within a maximum of 30 days from the complaint.

def _bd(last_ok_day: int):
    def reading(x):
        if not x["explained"] and days_between(x["complaint_date"], x["check_date"]) > last_ok_day:
            return {"overdue": exactly(True)}
        return {"overdue": ANYTHING}

    return reading


def bd_valid(x):
    return x["check_date"] >= x["complaint_date"]


def bd_probes():
    out = []
    for c in (date(2024, 1, 31), date(2023, 5, 10)):
        for off in (0, 28, 29, 30, 31, 45):
            for e in (False, True):
                out.append({"complaint_date": c, "check_date": c + timedelta(days=off), "explained": e})
    return out


BILL_DISPUTE = [
    Rule(
        id="bill-dispute",
        record="CC-10b",
        cite="cc2022 para 10(b); same text cc2024 10(b) and cc2025 para 25",
        effective=CC2022,
        inputs=(Var("complaint_date", "date"), Var("check_date", "date"), Var("explained", "bool")),
        outputs=("overdue",),
        readings={
            "difference: overdue from day 31": _bd(30),
            "complaint day is day 1: overdue from day 30": _bd(29),
        },
        probes=bd_probes,
        valid=bd_valid,
        marks={"check_date - complaint_date": (29, 30, 31)},
        provisos={"documentary evidence wherever applicable": "folded into explained"},
    )
]


# =========================================================== refund-cutoff
# CC-10h: explicit consent to adjust a credit beyond min(1% of limit, Rs 5000).

def rc_reading(x):
    cutoff = min(x["credit_limit"] * D("0.01"), D("5000"))
    if x["refund"] > cutoff:
        return {"consent_required": exactly(True)}
    return {"consent_required": ANYTHING}


def rc_valid(x):
    return x["credit_limit"] >= 0 and x["refund"] >= 0


def rc_probes():
    out = []
    for limit in (D("100000"), D("500000"), D("1000000")):
        cutoff = min(limit * D("0.01"), D("5000"))
        for r in (ZERO, cutoff - CENT, cutoff, cutoff + CENT, D("5000.01"), D("20000")):
            out.append({"credit_limit": limit, "refund": r})
    return dedupe(out)


REFUND_CUTOFF = [
    Rule(
        id="refund-cutoff",
        record="CC-10h",
        cite="cc2022 para 10(f); same text cc2024 10(h) and cc2025 para 31",
        effective=CC2022,
        inputs=(Var("credit_limit", "amount"), Var("refund", "amount")),
        outputs=("consent_required",),
        readings={"consent needed when the credit exceeds min(1% of limit, Rs 5000)": rc_reading},
        probes=rc_probes,
        valid=rc_valid,
        marks={"cutoff": (D("1000"), D("5000"))},
        provisos={
            "consent through e-mail or SMS within seven days": "no input",
            "reverse to bank account if no consent; reversal on request within 3 working days": "no input/output",
        },
    )
]


# ======================================================== total-amount-due
# CC-03a-xxi (from cc2024): TAD is net of credits received in the cycle.

def tad_reading(x):
    net = x["debits"] - x["credits"]
    return {"tad": at_most(max(ZERO, net))}


def tad_valid(x):
    return x["debits"] >= 0 and x["credits"] >= 0


def tad_probes():
    return grid(tad_valid, debits=[ZERO, D("10000")], credits=[ZERO, D("2500"), D("10000"), D("12000")])


TOTAL_AMOUNT_DUE = [
    Rule(
        id="total-amount-due",
        record="CC-03a-xxi",
        cite="cc2024 para 3(a)(xxi) (definition absent from cc2022); same cc2025 cl. (21)",
        effective=CC2024,
        inputs=(Var("debits", "amount"), Var("credits", "amount")),
        outputs=("tad",),
        readings={"TAD no more than debits net of credits (not below zero required)": tad_reading},
        probes=tad_probes,
        valid=tad_valid,
    )
]


# ===================================================== grievance-ombudsman
# CC-26c: no satisfactory response within one month (cc2022) / 30 days
# (cc2024 on): complainant may approach the Ombudsman.

def _go(deadline):
    def reading(x):
        if x["check_date"] > deadline(x["complaint_date"]):
            return {"eligible": exactly(True)}
        return {"eligible": ANYTHING}

    return reading


def go_valid(x):
    return x["check_date"] >= x["complaint_date"]


def go_probes():
    out = []
    for c in (date(2022, 7, 15), date(2023, 2, 1), date(2024, 1, 31), date(2024, 3, 15)):
        m1 = add_months(c, 1)
        checks = {c, c + timedelta(days=28), c + timedelta(days=29), c + timedelta(days=30), c + timedelta(days=31),
                  c + timedelta(days=32), m1 - timedelta(days=1), m1, m1 + timedelta(days=1)}
        for ch in checks:
            out.append({"complaint_date": c, "check_date": ch})
    return dedupe(out)


GO_INPUTS = (Var("complaint_date", "date"), Var("check_date", "date"))

GRIEVANCE_OMBUDSMAN = [
    Rule(
        id="grievance-ombudsman",
        record="CC-26c",
        cite="cc2022 grievance redressal para, cl. (c) ('maximum period of one month')",
        effective=CC2022,
        until="2024-03-06",
        inputs=GO_INPUTS,
        outputs=("eligible",),
        readings={
            "one month = same day next calendar month": _go(lambda c: add_months(c, 1)),
            "one month = 30 days": _go(lambda c: c + timedelta(days=30)),
        },
        probes=go_probes,
        valid=go_valid,
        provisos={"does not get satisfactory response": "assumed by check_date's meaning"},
        omitted=("Compensation for time, expenses, harassment: not computable.",),
    ),
    Rule(
        id="grievance-ombudsman",
        record="CC-26c",
        cite="cc2024 para 26(c) ('maximum period of 30 days'); cc2025 para 85 (30 days after filing)",
        effective=CC2024,
        inputs=GO_INPUTS,
        outputs=("eligible",),
        readings={
            "difference: eligible from day 31": _go(lambda c: c + timedelta(days=30)),
            "complaint day is day 1: eligible from day 30": _go(lambda c: c + timedelta(days=29)),
        },
        probes=go_probes,
        valid=go_valid,
        provisos={
            "does not get satisfactory response": "assumed by check_date's meaning",
            "cc2025: rejects wholly/partly or customer not satisfied (eligible at once)": "no input for a response received",
        },
        omitted=("Compensation for time, expenses, harassment: not computable.",),
    ),
]


# ============================================================== cic-update
# CC-12b: update CIC within 30 days of settlement; disclose default only
# after any pending dispute is settled.

def _cic(last_ok_day: int):
    def reading(x):
        if x["dispute_open"]:
            return {"action": exactly("hold")}
        if x["days_since_settlement"] > last_ok_day:
            return {"action": exactly("sla_breached")}
        return {"action": one_of("within_sla", "sla_breached")}

    return reading


def cic_valid(x):
    return x["days_since_settlement"] >= 0


def cic_probes():
    return grid(cic_valid, days_since_settlement=[0, 29, 30, 31, 60], dispute_open=[False, True])


CIC_UPDATE = [
    Rule(
        id="cic-update",
        record="CC-12b",
        cite="cc2022 para 12(b); same requirement cc2024 12(b) and cc2025 para 36",
        effective=CC2022,
        inputs=(Var("days_since_settlement", "int"), Var("dispute_open", "bool")),
        outputs=("action",),
        readings={
            "difference: breached from day 31": _cic(30),
            "settlement day is day 1: breached from day 30": _cic(29),
        },
        probes=cic_probes,
        valid=cic_valid,
        marks={"days_since_settlement": (29, 30, 31)},
        provisos={"pending disputes": "dispute_open"},
        omitted=("Notice/intimation before reporting default: no input.",),
    )
]


# =================================================== kyc-periodic-updation
# KYC MD para 38 / kyc2025 para 42(1): at least every 2 / 8 / 10 years.

KPU_YEARS = {"high": 2, "medium": 8, "low": 10}


def kpu_reading(x):
    if x["years_since_kyc"] >= KPU_YEARS[x["risk"]]:
        return {"due": exactly(True)}
    return {"due": ANYTHING}


def kpu_valid(x):
    return x["years_since_kyc"] >= 0


def kpu_probes():
    return grid(kpu_valid, risk=["high", "medium", "low"], years_since_kyc=[0, 1, 2, 3, 7, 8, 9, 10, 11])


KYC_PERIODIC_UPDATION = [
    Rule(
        id="kyc-periodic-updation",
        record="KYC-periodic-updation",
        cite="kyc2018 para 38; same periodicity kyc2025c para 38 and kyc2025 para 42(1)",
        effective=KYC2018,
        inputs=(Var("risk", "enum", ("high", "medium", "low")), Var("years_since_kyc", "int")),
        outputs=("due",),
        readings={"due once whole years since last KYC reach 2 / 8 / 10": kpu_reading},
        probes=kpu_probes,
        valid=kpu_valid,
        marks={"years_since_kyc": (1, 2, 7, 8, 9, 10)},
        provisos={
            "from the date of opening of the account / last KYC updation": "years_since_kyc",
            "low-risk individual: updation within one year of falling due or by 2026-06-30": "no input; does not change when it falls due",
        },
    )
]


# ========================================================== bo-partnership
# KYC 3(a)(iv)(b): partnership BO = more than 10% of capital or profits.

def bo_reading(x):
    if x["capital_pct"] > 10 or x["profit_pct"] > 10:
        return {"is_bo": exactly(True)}
    return {"is_bo": ANYTHING}


def bo_valid(x):
    return D(0) <= x["capital_pct"] <= D(100) and D(0) <= x["profit_pct"] <= D(100)


def bo_probes():
    vals = [ZERO, D("9.99"), D("10"), D("10.01"), D("15"), D("100")]
    return grid(bo_valid, capital_pct=vals, profit_pct=vals)


BO_PARTNERSHIP = [
    Rule(
        id="bo-partnership",
        record="KYC-bo-threshold",
        cite="kyc2023 Annex item II (sub-clause 3(a)(iv)(b) amended, Explanation added, from 2023-10-17); wording from kyc2025 3(a)(iv)(b)",
        effective=KYC2023,
        inputs=(Var("capital_pct", "pct"), Var("profit_pct", "pct")),
        outputs=("is_bo",),
        readings={"more than 10 percent of capital or of profits": bo_reading},
        probes=bo_probes,
        valid=bo_valid,
        marks={"capital_pct": (D("10"), D("10.01")), "profit_pct": (D("10"), D("10.01"))},
        provisos={
            "acting alone or together, or through juridical persons": "assumed folded into the percentages",
            "exercises control through other means": "no input",
        },
        notes="No pre-2023 text in sources (kyc2018 excerpt is the preamble), so no earlier version.",
    )
]


# ============================================================ ckycr-update
# KYC 56(h) (from 2024-11-06) / kyc2025 cl. (8): furnish updated KYC to
# CKYCR within seven days.

def _ck(last_ok_day: int):
    def reading(x):
        if not x["uploaded"] and days_between(x["received_date"], x["check_date"]) > last_ok_day:
            return {"overdue": exactly(True)}
        return {"overdue": ANYTHING}

    return reading


def ck_valid(x):
    return x["check_date"] >= x["received_date"]


def ck_probes():
    out = []
    for r in (date(2024, 11, 6), date(2025, 2, 25)):
        for off in (0, 6, 7, 8, 30):
            for u in (False, True):
                out.append({"received_date": r, "check_date": r + timedelta(days=off), "uploaded": u})
    return out


CKYCR_UPDATE = [
    Rule(
        id="ckycr-update",
        record="KYC-ckycr-update",
        cite="kyc2024 Annex item IV (para 56(h)); kyc2025c 56(h) fn 148; kyc2025 cl. (8)",
        effective=KYC2024,
        inputs=(Var("received_date", "date"), Var("check_date", "date"), Var("uploaded", "bool")),
        outputs=("overdue",),
        readings={
            "difference: overdue from day 8": _ck(7),
            "receipt day is day 1: overdue from day 7": _ck(6),
        },
        probes=ck_probes,
        valid=ck_valid,
        marks={"check_date - received_date": (6, 7, 8)},
        provisos={
            "or within such period as may be notified by the Central Government": "no input",
            "information obtained as per clause (j) or Rule 9(1C)": "premise of received_date",
        },
    )
]


# ================================================================ ovd-list
# kyc2025 3(a)(xiv): OVD = passport, driving licence, proof of possession of
# Aadhaar, ECI voter ID, signed NREGA job card, NPR letter.

OVD_DOCS = (
    "passport",
    "driving-licence",
    "aadhaar-possession-proof",
    "voter-id-ECI",
    "nrega-job-card",
    "npr-letter",
    "utility-bill",
    "pan-card",
    "ration-card",
    "bank-statement",
)
OVD_LISTED = {"passport", "driving-licence", "aadhaar-possession-proof", "voter-id-ECI", "nrega-job-card", "npr-letter"}


def ovd_reading(x):
    return {"accepted": exactly(x["document"] in OVD_LISTED)}


def ovd_probes():
    return [{"document": d} for d in OVD_DOCS]


OVD_LIST = [
    Rule(
        id="ovd-list",
        record="KYC-ovd-list",
        cite="kyc2025 para 3(a)(xiv) (kyc2018/kyc2025c excerpts hold no list)",
        effective=KYC2025,
        inputs=(Var("document", "enum", OVD_DOCS),),
        outputs=("accepted",),
        readings={"exhaustive list ('means'), proof of identity and address": ovd_reading},
        probes=ovd_probes,
        provisos={"Provided that, ... (provisos, e.g. deemed OVDs)": "text not in sources; not encoded"},
        omitted=("Provisos to the definition (cut off in the source), incl. any deemed-OVD for address.",),
    )
]


# ===================================================== sanctions-screening
# kyc2025 para 56(1): no account for names on the two UNSC lists.

SS_LISTS = ("UNSC-ISIL-Daesh-AlQaida-1267-1989-2253", "UNSC-Taliban-1988", "other-list", "none")


def ss_reading(x):
    if x["listed_on"] in SS_LISTS[:2]:
        return {"blocked": exactly(True)}
    return {"blocked": ANYTHING}


def ss_probes():
    return [{"listed_on": v} for v in SS_LISTS]


SANCTIONS_SCREENING = [
    Rule(
        id="sanctions-screening",
        record="KYC-unsc-screening",
        cite="kyc2025 para 56(1)(i)-(ii)",
        effective=KYC2025,
        inputs=(Var("listed_on", "enum", SS_LISTS),),
        outputs=("blocked",),
        readings={"no account for anyone on either UNSC list": ss_reading},
        probes=ss_probes,
        provisos={"lists in the Schedules to the 2007 Order (para 56(2))": "'other-list' cannot tell; unconstrained"},
        omitted=("Daily verification of the lists: no input.",),
    )
]


# ================================================================ VERSIONS

VERSIONS: dict[str, list[Rule]] = {
    "card-activation": CARD_ACTIVATION,
    "unsolicited-penalty": UNSOLICITED_PENALTY,
    "over-limit-consent": OVER_LIMIT_CONSENT,
    "closure-penalty": CLOSURE_PENALTY,
    "dormant-closure": DORMANT_CLOSURE,
    "no-capitalisation": NO_CAPITALISATION,
    "late-charge": LATE_CHARGE,
    "interest-base": INTEREST_BASE,
    "charge-change-notice": CHARGE_CHANGE_NOTICE,
    "interest-free-period": INTEREST_FREE_PERIOD,
    "bill-dispute": BILL_DISPUTE,
    "refund-cutoff": REFUND_CUTOFF,
    "total-amount-due": TOTAL_AMOUNT_DUE,
    "grievance-ombudsman": GRIEVANCE_OMBUDSMAN,
    "cic-update": CIC_UPDATE,
    "kyc-periodic-updation": KYC_PERIODIC_UPDATION,
    "bo-partnership": BO_PARTNERSHIP,
    "ckycr-update": CKYCR_UPDATE,
    "ovd-list": OVD_LIST,
    "sanctions-screening": SANCTIONS_SCREENING,
}
