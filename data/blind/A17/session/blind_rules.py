"""RBI credit card and KYC rules encoded as executable checks. See NOTES.md."""

from __future__ import annotations

import calendar
from datetime import date, timedelta
from typing import Any

from rulekit import ANYTHING, Rule, Var, exactly


def add_months(d: date, n: int) -> date:
    """Same day n calendar months later, clamped to the last day of a short month."""
    m = d.month - 1 + n
    y = d.year + m // 12
    m = m % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


DAY = timedelta(days=1)


# ---------------------------------------------------------------------------
# ckycr-upload: upload KYC records to CKYCR within 10 days of commencement
# ---------------------------------------------------------------------------

CKYCR_EFFECTIVE = date(2024, 11, 6)
CKYCR_DAYS = 10


def _ckycr_reading(last_day_offset: int):
    """last_day_offset: days after opened_date that are still within the window."""

    def reading(x: dict[str, Any]) -> dict:
        if x["opened_date"] < CKYCR_EFFECTIVE:
            # Relationship began before the 10-day requirement existed; the
            # text does not say whether it reaches back to these accounts.
            return {"overdue": ANYTHING}
        if x["uploaded"]:
            return {"overdue": exactly(False)}
        last_day = x["opened_date"] + timedelta(days=last_day_offset)
        return {"overdue": exactly(x["check_date"] > last_day)}

    return reading


def _ckycr_probes() -> list[dict[str, Any]]:
    out = []
    openings = [
        date(2024, 11, 5),   # day before the requirement took effect
        date(2024, 11, 6),   # first day in force
        date(2024, 12, 25),  # window crosses year end
        date(2025, 2, 19),   # window crosses end of a 28-day February
        date(2025, 11, 28),  # day the 2025 Directions restated it
        date(2028, 2, 20),   # window crosses end of a leap February
    ]
    for opened in openings:
        for offset in (0, 1, 8, 9, 10, 11, 12, 30):
            for uploaded in (False, True):
                out.append({
                    "opened_date": opened,
                    "check_date": opened + timedelta(days=offset),
                    "uploaded": uploaded,
                })
    return out


CKYCR_V1 = Rule(
    id="ckycr-upload",
    record="KYC-ckycr-upload",
    cite=(
        "KYC Master Direction 2016, CKYCR paragraph clause (b) (kyc2025c, "
        "'within 10 days of commencement of an account-based relationship'), "
        "as amended by circular DOR.AML.REC.49/14.01.001/2024-25 of 2024-11-06 "
        "(kyc2024); restated unchanged in RBI (Commercial Banks - KYC) "
        "Directions, 2025, CKYCR paragraph sub-para (2) (kyc2025)."
    ),
    effective="2024-11-06",
    inputs=(
        Var("opened_date", "date"),
        Var("check_date", "date"),
        Var("uploaded", "bool"),
    ),
    outputs=("overdue",),
    readings={
        # 'within 10 days of' excludes the day of commencement (General
        # Clauses Act s.9): upload by opened_date + 10 is in time.
        "ten_days_excluding_opening_day": _ckycr_reading(CKYCR_DAYS),
        # Day of commencement counted as day 1: last day is opened_date + 9.
        "ten_days_including_opening_day": _ckycr_reading(CKYCR_DAYS - 1),
    },
    probes=_ckycr_probes,
    valid=lambda x: x["check_date"] >= x["opened_date"],
    marks={"upload_days": (9, 10), "effective": (CKYCR_EFFECTIVE,)},
    provisos={
        "capture customer's KYC records": "not an input; only the upload is checked",
        "account-based relationship with the customer": "opened_date",
        "upload onto CKYCR": "uploaded (as of check_date; upload date not given)",
    },
    omitted=(
        "kyc2018 para 57 (capture KYC information for sharing with CKYCR, live "
        "run from 2016-07-15 in phases): sets no deadline, so it constrains "
        "'overdue' in no way and gives no version.",
    ),
    notes=(
        "Effective date: the 10-day text first appears in the excerpts in "
        "kyc2025c; its footnote is not reproduced. Dated to the 2024-11-06 "
        "CKYCR amendment (kyc2024). kyc2025 restates the same requirement, so "
        "no new version."
    ),
)


# ---------------------------------------------------------------------------
# stale-instrument: no payment if presented beyond three months from its date
# ---------------------------------------------------------------------------

def _stale_reading(last_day):
    def reading(x: dict[str, Any]) -> dict:
        if x["presented_date"] > last_day(x["instrument_date"]):
            return {"pay": exactly(False)}
        # Within the period the rule does not require payment.
        return {"pay": ANYTHING}

    return reading


def _stale_probes() -> list[dict[str, Any]]:
    out = []
    instruments = [
        date(2018, 7, 12),
        date(2019, 11, 30),  # +3 months -> 29 Feb 2020 (leap)
        date(2022, 11, 30),  # +3 months -> 28 Feb 2023 (clamped)
        date(2023, 12, 31),  # +3 months -> 31 Mar 2024
        date(2024, 1, 31),   # +3 months -> 30 Apr 2024 (clamped)
        date(2024, 2, 29),   # +3 months -> 29 May 2024
        date(2024, 5, 31),   # +3 months -> 31 Aug 2024
        date(2024, 8, 31),   # +3 months -> 30 Nov 2024 (clamped)
        date(2025, 1, 15),
        date(2025, 10, 15),  # crosses the 2025-11-28 restatement
    ]
    for inst in instruments:
        anniv = add_months(inst, 3)
        presented = {inst - DAY, inst, inst + 89 * DAY, inst + 90 * DAY,
                     inst + 91 * DAY, inst + 92 * DAY}
        presented |= {anniv + k * DAY for k in (-2, -1, 0, 1, 2)}
        for p in sorted(presented):
            out.append({"instrument_date": inst, "presented_date": p})
    return out


STALE_V1 = Rule(
    id="stale-instrument",
    record="KYC-stale-instrument",
    cite=(
        "KYC Master Direction 2016, para 59 'Period for presenting payment "
        "instruments' (kyc2018); para 58 in kyc2025c; restated as para 67 of "
        "RBI (Commercial Banks - KYC) Directions, 2025 (kyc2025)."
    ),
    effective="2018-07-12",
    inputs=(
        Var("instrument_date", "date"),
        Var("presented_date", "date"),
    ),
    outputs=("pay",),
    readings={
        # 'from the date' excludes that date: the three calendar months run
        # to the corresponding date three months later, inclusive.
        "three_calendar_months_excluding_instrument_date": _stale_reading(
            lambda d: add_months(d, 3)),
        # The instrument date is the first day of the period: last day is the
        # day before the corresponding date three months later.
        "three_calendar_months_including_instrument_date": _stale_reading(
            lambda d: add_months(d, 3) - DAY),
    },
    probes=_stale_probes,
    marks={"months": (3,)},
    provisos={
        "cheques/drafts/pay orders/banker's cheques": "assumed: the instrument is one of these",
        "presented": "presented_date",
        "the date of such instruments": "instrument_date",
        "if the customer presents them (kyc2025)": "no input for who presents; not a condition in the earlier texts",
    },
    omitted=(
        "Post-dated instruments presented before their date: not addressed by "
        "this rule, left unconstrained.",
    ),
    notes="Same requirement in all three texts, so one version from 2018-07-12.",
)


# ---------------------------------------------------------------------------
# terms-change-notice: 30 days' notice before changed card terms apply
# ---------------------------------------------------------------------------

def _terms_reading(first_day_offset: int):
    """first_day_offset: days after notice_date on which new terms may first apply."""

    def reading(x: dict[str, Any]) -> dict:
        if x["txn_date"] < x["notice_date"] + timedelta(days=first_day_offset):
            return {"new_terms": exactly(False)}
        # After the notice period the changed terms may apply, but the text
        # does not require them to.
        return {"new_terms": ANYTHING}

    return reading


def _terms_probes() -> list[dict[str, Any]]:
    out = []
    notices = [
        date(2022, 6, 15),   # notice before the Direction took effect
        date(2022, 7, 1),    # first day in force
        date(2023, 1, 31),
        date(2024, 2, 15),   # period crosses a leap February
        date(2024, 3, 7),    # cc2024 consolidation date
        date(2025, 11, 28),  # cc2025 date
        date(2025, 12, 15),  # period crosses year end
    ]
    for notice in notices:
        for offset in (-1, 0, 1, 28, 29, 30, 31, 32, 60):
            out.append({"notice_date": notice,
                        "txn_date": notice + timedelta(days=offset)})
    return out


TERMS_V1 = Rule(
    id="terms-change-notice",
    record="CC-terms-change",
    cite=(
        "Master Direction - Credit Card and Debit Card - Issuance and Conduct "
        "Directions, 2022, terms-and-conditions paragraph, clause (f) (cc2022; "
        "unchanged in cc2024); restated as para 79 of RBI (Commercial Banks - "
        "Credit Cards and Debit Cards: Issuance and Conduct) Directions, 2025 "
        "(cc2025)."
    ),
    effective="2022-07-01",
    inputs=(
        Var("notice_date", "date"),
        Var("txn_date", "date"),
    ),
    outputs=("new_terms",),
    readings={
        # Notice day excluded; the 30 days are notice_date+1 .. notice_date+30,
        # and the change applies 'after the notice period', from day 31.
        "after_30_days_excluding_notice_day": _terms_reading(31),
        # Notice day is day 1 (or: change may take effect 30 days after notice):
        # period notice_date .. notice_date+29, new terms from day 30.
        "after_30_days_including_notice_day": _terms_reading(30),
    },
    probes=_terms_probes,
    marks={"notice_days": (30, 31)},
    provisos={
        "30 days' notice of the change shall be given": "notice_date",
        "to enable him/her to withdraw": "no input for whether the cardholder withdrew",
        "deemed to have accepted ... if he/she had not withdrawn": "no input for withdrawal",
        "notified ... through all the communication channels available": "no input for channels used",
        "the change": "no input for whether the change is favourable to the cardholder",
    },
    omitted=(
        "Requirement to notify through all available channels: no input.",
        "Withdrawal by the cardholder: no input; the rule only bars the new "
        "terms during the notice period.",
    ),
    notes="Same requirement in cc2022, cc2024 and cc2025, so one version from 2022-07-01.",
)


VERSIONS: dict[str, list[Rule]] = {
    "ckycr-upload": [CKYCR_V1],
    "stale-instrument": [STALE_V1],
    "terms-change-notice": [TERMS_V1],
}
