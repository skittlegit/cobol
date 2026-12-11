"""A3: a second, blind encoding of the rulebook, and the comparison.

``packet(folder)`` writes what the blind session gets: the verbatim text of
each rule's paragraphs in every pinned document, the dated facts the texts
alone do not give, the template interface (``rulekit.py``, the core of
:mod:`rules` without any rule), and for each rule the names, kinds and
meanings of its inputs and outputs. It gets no thresholds, readings, versions
or provisos: those are what it encodes.

``compare(theirs)`` runs both rulebooks over the boundary inputs of both, on
every date either changes version, and lists where they disagree: on whether
an input is valid, on what breaks every reading (a proven finding) or some
reading (depends on reading), on invariance, and on the source.
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import inspect
import itertools
import json
import re
import sys
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

from cobol_archaeologist import rules
from cobol_archaeologist.rules import Rule

ROOT = Path(__file__).resolve().parents[2]
TEXT = ROOT / "data" / "regulations" / "text"

# ------------------------------------------------------------------ sources

DOCS = {
    "cc2022": (
        "rbi-cc-dc-master-direction-2022-as-issued",
        (
            "RBI Master Direction - Credit Card and Debit Card - Issuance and Conduct "
            "Directions, 2022, as issued on 2022-04-21. Its para 1(b): 'These "
            "Directions shall be effective from July 01, 2022.'"
        ),
    ),
    "cc2024": (
        "rbi-cc-dc-master-direction-2022-consolidated-2024",
        (
            "The same Master Direction, updated as on 2024-03-07. The consolidation "
            "marks amended passages with footnote numerals but does not say when each "
            "amendment took effect; take 2024-03-07 for any change between the two."
        ),
    ),
    "cc2025": (
        "rbi-commercial-banks-cc-dc-directions-2025",
        (
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and Conduct) "
            "Directions, 2025 (RBI/DOR/2025-26/155, 2025-11-28). Its para 2: 'These "
            "Directions shall come into force with immediate effect.' It repeals the "
            "2022 Master Direction."
        ),
    ),
    "kyc2018": (
        "rbi-kyc-master-direction-2016-pre-2023-10-consolidation",
        (
            "RBI Master Direction - Know Your Customer (KYC) Direction, 2016 "
            "(2016-02-25), as consolidated through 2018-07-12."
        ),
    ),
    "kyc2025c": (
        "rbi-kyc-master-direction-2016-final-consolidation",
        (
            "The same KYC Master Direction as last consolidated (updated as on "
            "2025-08-14). Footnotes in the text give the circulars that amended it."
        ),
    ),
    "kyc2023": (
        "rbi-kyc-amendment-2023-10-17",
        (
            "Annex to the RBI circular of 2023-10-17 amending the KYC Master "
            "Direction, in force from that date."
        ),
    ),
    "kyc2024": (
        "rbi-kyc-amendment-2024-11-06",
        (
            "Annex to the RBI circular DOR.AML.REC.49/14.01.001/2024-25 of 2024-11-06 "
            "amending the KYC Master Direction, in force from that date."
        ),
    ),
    "kyc2025": (
        "rbi-kyc-directions-2025",
        (
            "RBI (Commercial Banks - Know Your Customer) Directions, 2025 "
            "(RBI/DOR/2025-26/169, 2025-11-28), in force from that date. It repeals "
            "the 2016 Master Direction for commercial banks."
        ),
    ),
}

FACTS = [
    (
        "RBI's FAQ on the 2022 card Master Direction (Q7) says paragraph 9(b)(ii) "
        "applies from 2022-10-01."
    ),
    (
        "The earliest pinned KYC text is the consolidation through 2018-07-12; treat "
        "its content as in force from that date unless a footnote dates it."
    ),
    (
        "SECONDARY SOURCE ONLY. An RBI amendment of 2026-04-27 (RBI/2026-27/29, "
        "DOR.STR.REC.11/24-01-041/2026-27), effective 2027-04-01, replaces card "
        "paragraph 23(5). Its PDF is not pinned; secondary copies report that it "
        "allows late payment charges only when the account is more than three days "
        "past due, counted from the due date, and only on the amount outstanding "
        "after the due date. A version built on it must have source='secondary'."
    ),
]


@dataclass(frozen=True)
class Excerpt:
    doc: str  # key of DOCS
    chunk: str  # chunk id in the text file
    item: str = ""  # the item within it, when the chunk holds several
    find: str = ""  # text that picks the chunk when several share the id


SOURCES: dict[str, list[Excerpt]] = {
    "card-activation": [
        Excerpt("cc2022", "cc-md-2022-as-issued::6(a)", "vi"),
        Excerpt("cc2024", "cc-md-2022-consol-2024::6(a)", "vi"),
        Excerpt("cc2025", "cc-dc-directions-2025::11(6)"),
    ],
    "unsolicited-penalty": [
        Excerpt("cc2022", "cc-md-2022-as-issued::6(a)", "iv"),
        Excerpt("cc2024", "cc-md-2022-consol-2024::6(a)", "iv"),
        Excerpt("cc2025", "cc-dc-directions-2025::11(4)"),
    ],
    "over-limit-consent": [
        Excerpt("cc2022", "cc-md-2022-as-issued::6(b)", "v"),
        Excerpt("cc2024", "cc-md-2022-consol-2024::6(b)", "v"),
        Excerpt("cc2025", "cc-dc-directions-2025::12(5)"),
    ],
    "closure-penalty": [
        Excerpt("cc2022", "cc-md-2022-as-issued::8(a)"),
        Excerpt("cc2024", "cc-md-2022-consol-2024::8(a)"),
        Excerpt("cc2025", "cc-dc-directions-2025::19"),
    ],
    "dormant-closure": [
        Excerpt("cc2022", "cc-md-2022-as-issued::8(b)"),
        Excerpt("cc2024", "cc-md-2022-consol-2024::8(b)"),
        Excerpt("cc2025", "cc-dc-directions-2025::20"),
    ],
    "no-capitalisation": [
        Excerpt("cc2022", "cc-md-2022-as-issued::9(b)", "ii"),
        Excerpt("cc2024", "cc-md-2022-consol-2024::9(b)", "ii"),
        Excerpt("cc2025", "cc-dc-directions-2025::23(2)"),
    ],
    "late-charge": [
        Excerpt("cc2022", "cc-md-2022-as-issued::9(b)", "v"),
        Excerpt("cc2024", "cc-md-2022-consol-2024::9(b)", "v"),
        Excerpt("cc2025", "cc-dc-directions-2025::23(5)"),
    ],
    "interest-base": [
        Excerpt("cc2022", "cc-md-2022-as-issued::9(b)"),
        Excerpt("cc2024", "cc-md-2022-consol-2024::9(b)", "vi"),
        Excerpt("cc2025", "cc-dc-directions-2025::23(6)"),
    ],
    "charge-change-notice": [
        Excerpt("cc2022", "cc-md-2022-as-issued::9(b)", "vi"),
        Excerpt("cc2024", "cc-md-2022-consol-2024::9(b)", "vii"),
        Excerpt("cc2025", "cc-dc-directions-2025::23(7)"),
    ],
    "interest-free-period": [
        Excerpt("cc2022", "cc-md-2022-as-issued::10(a)"),
        Excerpt("cc2024", "cc-md-2022-consol-2024::10(a)"),
        Excerpt("cc2025", "cc-dc-directions-2025::24"),
    ],
    "bill-dispute": [
        Excerpt("cc2022", "cc-md-2022-as-issued::10(b)"),
        Excerpt("cc2024", "cc-md-2022-consol-2024::10(b)"),
        Excerpt("cc2025", "cc-dc-directions-2025::25"),
    ],
    "refund-cutoff": [
        Excerpt("cc2022", "cc-md-2022-as-issued::10(f)"),
        Excerpt("cc2024", "cc-md-2022-consol-2024::10(h)"),
        Excerpt("cc2025", "cc-dc-directions-2025::31"),
    ],
    "total-amount-due": [
        Excerpt("cc2022", "cc-md-2022-as-issued::3(a)"),
        Excerpt("cc2024", "cc-md-2022-consol-2024::3(a)", "xxi"),
        Excerpt("cc2025", "cc-dc-directions-2025::5(21)"),
    ],
    "grievance-ombudsman": [
        Excerpt("cc2022", "cc-md-2022-as-issued::26(c)"),
        Excerpt("cc2024", "cc-md-2022-consol-2024::26(c)"),
        Excerpt("cc2025", "cc-dc-directions-2025::85"),
    ],
    "cic-update": [
        Excerpt("cc2022", "cc-md-2022-as-issued::12(b)"),
        Excerpt("cc2024", "cc-md-2022-consol-2024::12(b)"),
        Excerpt("cc2025", "cc-dc-directions-2025::36"),
    ],
    "kyc-periodic-updation": [
        Excerpt("kyc2018", "kyc-md-2016-consol-pre-2023-10::38", find="Periodic"),
        Excerpt("kyc2025c", "kyc-md-2016-final-consol::38", find="Periodic"),
        Excerpt("kyc2025", "kyc-directions-2025::42(1)"),
    ],
    "bo-partnership": [
        Excerpt(
            "kyc2018",
            "kyc-md-2016-consol-pre-2023-10::2",
            "3(a)(iv)(b)",
            find="“Control” shall include",
        ),
        Excerpt("kyc2023", "kyc-amend-2023-10-17::front-1", "Section 3, BO"),
        Excerpt(
            "kyc2025c",
            "kyc-md-2016-final-consol::2",
            "3(a)(iv)(b)",
            find="“Control” shall include",
        ),
        Excerpt("kyc2025", "kyc-directions-2025::5(iv)(b)"),
    ],
    "ckycr-update": [
        Excerpt("kyc2018", "kyc-md-2016-consol-pre-2023-10::57", find="CDD Procedure"),
        Excerpt("kyc2024", "kyc-amend-2024-11-06::front-2", "IV, para 56(h)"),
        Excerpt("kyc2025c", "kyc-md-2016-final-consol::56(h)"),
        Excerpt("kyc2025", "kyc-directions-2025::65(8)"),
    ],
    "ckycr-upload": [
        Excerpt("kyc2018", "kyc-md-2016-consol-pre-2023-10::57", find="CDD Procedure"),
        Excerpt("kyc2025c", "kyc-md-2016-final-consol::56(b)"),
        Excerpt("kyc2025", "kyc-directions-2025::65(2)"),
    ],
    "stale-instrument": [
        Excerpt("kyc2018", "kyc-md-2016-consol-pre-2023-10::59", find="Period for"),
        Excerpt("kyc2025c", "kyc-md-2016-final-consol::58", find="Period for"),
        Excerpt("kyc2025", "kyc-directions-2025::67"),
    ],
    "terms-change-notice": [
        Excerpt("cc2022", "cc-md-2022-as-issued::24(f)"),
        Excerpt("cc2024", "cc-md-2022-consol-2024::24(f)"),
        Excerpt("cc2025", "cc-dc-directions-2025::79"),
    ],
    "otp-balance-cap": [
        Excerpt("kyc2025", "kyc-directions-2025::25"),
        Excerpt("kyc2025", "kyc-directions-2025::25(3)"),
    ],
    "otp-credit-cap": [
        Excerpt("kyc2025", "kyc-directions-2025::25"),
        Excerpt("kyc2025", "kyc-directions-2025::25(4)"),
    ],
    "otp-one-year": [
        Excerpt("kyc2025", "kyc-directions-2025::25"),
        Excerpt("kyc2025", "kyc-directions-2025::25(6)"),
        Excerpt("kyc2025", "kyc-directions-2025::25(7)"),
    ],
    "small-account-limits": [
        Excerpt("kyc2025", "kyc-directions-2025::28"),
        Excerpt("kyc2025", "kyc-directions-2025::28(1)"),
        Excerpt("kyc2025", "kyc-directions-2025::28(2)"),
        Excerpt("kyc2025", "kyc-directions-2025::28(3)"),
        Excerpt("kyc2025", "kyc-directions-2025::28(4)(iv)"),
        Excerpt("kyc2025", "kyc-directions-2025::28(4)(ix)"),
    ],
    "small-account-period": [
        Excerpt("kyc2025", "kyc-directions-2025::28"),
        Excerpt("kyc2025", "kyc-directions-2025::28(4)(v)"),
        Excerpt("kyc2025", "kyc-directions-2025::28(4)(vi)"),
        Excerpt("kyc2025", "kyc-directions-2025::28(4)(vii)"),
    ],
    "low-risk-grace": [
        Excerpt("kyc2025", "kyc-directions-2025::42(1)"),
        Excerpt("kyc2025", "kyc-directions-2025::42(2)"),
    ],
    "ovd-list": [
        Excerpt(
            "kyc2018",
            "kyc-md-2016-consol-pre-2023-10::2",
            "3(a)(xiv)",
            find="“Control” shall include",
        ),
        Excerpt(
            "kyc2025c",
            "kyc-md-2016-final-consol::2",
            "3(a)(xiv)",
            find="“Control” shall include",
        ),
        Excerpt("kyc2025", "kyc-directions-2025::5(xiv)"),
        # The provisos to 5(xiv), which the text file numbers 5(1)(a)-(d).
        Excerpt(
            "kyc2025", "kyc-directions-2025::5(1)(a)", find="possession of Aadhaar"
        ),
        Excerpt("kyc2025", "kyc-directions-2025::5(1)(uidai)", find="(UIDAI) issues"),
        Excerpt("kyc2025", "kyc-directions-2025::5(1)(b)", find="updated address"),
        Excerpt("kyc2025", "kyc-directions-2025::5(1)(c)", find="current address"),
        Excerpt("kyc2025", "kyc-directions-2025::5(1)(d)", find="foreign national"),
    ],
    "sanctions-screening": [
        Excerpt("kyc2025", "kyc-directions-2025::56"),
        Excerpt("kyc2025", "kyc-directions-2025::56(1)"),
        Excerpt("kyc2025", "kyc-directions-2025::56(prevention)"),
        Excerpt("kyc2025", "kyc-directions-2025::56(1)(i)"),
        Excerpt("kyc2025", "kyc-directions-2025::56(1)(ii)"),
        Excerpt("kyc2025", "kyc-directions-2025::56(2)"),
    ],
}

# ---------------------------------------------------------------- interface

# For each rule: what each input and output means, in the program's world.
# Kinds and enum values come from :mod:`rules`; output kinds are given here.
INTERFACE: dict[str, dict[str, Any]] = {
    "card-activation": {
        "inputs": {
            "days_since_issue": "Days from the day the card was issued to the day "
            "of the check (the difference of the two dates).",
            "activated": "The cardholder has activated the card.",
            "consent_sought": "The issuer has sought the cardholder's OTP-based "
            "consent to activate the card.",
            "consent": "The cardholder has given that consent.",
            "working_days_since_sought": "Working days from the day consent was "
            "sought to the day of the check (0 if not sought).",
            "renewed": "The card is a renewed or replaced card.",
            "dues": "Amount outstanding on the card account.",
        },
        "outputs": {
            "seek_consent": ("bool", "The program seeks OTP-based consent now."),
            "close": ("bool", "The program closes the card account now."),
            "closure_charge": (
                "amount",
                "Charge levied on the cardholder for the closure.",
            ),
        },
    },
    "unsolicited-penalty": {
        "inputs": {
            "charges": "Charges billed to the recipient of a card issued or "
            "upgraded, and activated, without their consent.",
        },
        "outputs": {
            "penalty": ("amount", "Penalty the issuer pays the recipient."),
            "reversed": ("amount", "Amount of those charges the issuer reverses."),
        },
    },
    "over-limit-consent": {
        "inputs": {
            "projected_balance": "The card's balance if the transaction is posted.",
            "credit_limit": "The credit limit sanctioned and advised to the cardholder.",
            "consent": "The cardholder has given explicit consent to exceed it.",
        },
        "outputs": {
            "posted": ("bool", "The program posts the transaction."),
        },
    },
    "closure-penalty": {
        "inputs": {
            "elapsed_days": "Days from the day of the closure request to the day "
            "of the check (the difference of the two dates), the card still open.",
            "weekend_days": "How many of those days are Saturdays or Sundays.",
            "holiday_days": "How many of those days are other bank holidays.",
            "outstanding": "Dues outstanding on the card account.",
        },
        "outputs": {
            "penalty": (
                "amount",
                (
                    "Penalty the issuer has paid the cardholder for "
                    "the delay, as of the day of the check."
                ),
            ),
        },
    },
    "dormant-closure": {
        "inputs": {
            "last_used": "Day the card was last used.",
            "check_date": "Day of the check.",
            "intimated": "The issuer has told the cardholder it will close the card.",
            "days_since_intimation": "Days since that intimation (0 if none).",
            "reply": "The cardholder has replied to the intimation.",
            "dues": "Amount outstanding on the card account.",
        },
        "outputs": {
            "intimate": ("bool", "The program sends the intimation now."),
            "close": ("bool", "The program closes the card now."),
        },
    },
    "no-capitalisation": {
        "inputs": {
            "balance": "Outstanding balance from transactions, without unpaid "
            "charges, levies or taxes.",
            "unpaid_charges": "Unpaid charges, levies and taxes billed to the card.",
        },
        "outputs": {
            "interest": ("amount", "Interest the program charges for the cycle."),
        },
    },
    "late-charge": {
        "inputs": {
            "days_past_due": "Days from the payment due date to the day of the "
            "check (0 on the due date).",
            "outstanding": "Amount still unpaid after the due date.",
            "total_due": "The Total Amount Due on the statement.",
        },
        "outputs": {
            "charge": ("amount", "Late payment (penal) charge levied."),
        },
    },
    "interest-base": {
        "inputs": {
            "outstanding": "Outstanding amount before any adjustment.",
            "payments": "Payments received.",
            "refunds": "Refunds credited.",
            "reversals": "Reversed transactions credited.",
            "rate_pct": "Interest rate for the period, in percent.",
        },
        "outputs": {
            "interest": ("amount", "Interest charged for the period."),
        },
    },
    "charge-change-notice": {
        "inputs": {
            "notice_date": "Day the cardholder was given notice of a change in a charge.",
            "change_date": "Day from which the issuer applies the changed charge.",
            "txn_date": "Day of a transaction the charge may apply to.",
        },
        "outputs": {
            "new_charge": (
                "bool",
                "The program applies the changed charge to that transaction.",
            ),
        },
    },
    "interest-free-period": {
        "inputs": {
            "statement_date": "Day the billing statement is sent.",
        },
        "outputs": {
            "due_date": (
                "date",
                "Payment due date the program sets, after which interest starts.",
            ),
        },
    },
    "bill-dispute": {
        "inputs": {
            "complaint_date": "Day the cardholder protested the bill.",
            "check_date": "Day of the check.",
            "explained": "The issuer has given the explanation (and documentary "
            "evidence where applicable).",
        },
        "outputs": {
            "overdue": (
                "bool",
                (
                    "The program flags the complaint as past the time "
                    "allowed for the explanation."
                ),
            ),
        },
    },
    "refund-cutoff": {
        "inputs": {
            "credit_limit": "The card's credit limit.",
            "refund": "A credit from a refund, failed or reversed transaction that "
            "the issuer would adjust against another loan or credit facility.",
        },
        "outputs": {
            "consent_required": (
                "bool",
                (
                    "The program requires the cardholder's "
                    "explicit consent before that adjustment."
                ),
            ),
        },
    },
    "total-amount-due": {
        "inputs": {
            "debits": "Total of all debits for the billing cycle, including any "
            "balance brought forward.",
            "credits": "Credits received during the billing cycle.",
        },
        "outputs": {
            "tad": ("amount", "Total Amount Due printed on the statement."),
        },
    },
    "grievance-ombudsman": {
        "inputs": {
            "complaint_date": "Day the complaint was lodged with the issuer.",
            "check_date": "Day of the check. No satisfactory response has been "
            "received by then.",
        },
        "outputs": {
            "eligible": (
                "bool",
                (
                    "The program treats the complainant as free to "
                    "approach the RBI Ombudsman."
                ),
            ),
        },
    },
    "cic-update": {
        "inputs": {
            "days_since_settlement": "Days since a cardholder reported to a credit "
            "information company as a defaulter settled their dues, the status "
            "not yet updated.",
            "dispute_open": "A dispute on the card is pending.",
        },
        "outputs": {
            "action": (
                "enum",
                (
                    "What the program does: 'hold' withholds disclosure "
                    "of the default; 'within_sla' treats the status update as "
                    "not yet overdue; 'sla_breached' flags it as overdue."
                ),
                ("hold", "within_sla", "sla_breached"),
            ),
        },
    },
    "kyc-periodic-updation": {
        "inputs": {
            "risk": "The customer's risk category.",
            "years_since_kyc": "Whole years since the customer's last KYC updation.",
        },
        "outputs": {
            "due": ("bool", "The program marks periodic updation as due."),
        },
    },
    "bo-partnership": {
        "inputs": {
            "capital_pct": "Percent of the partnership's capital a natural person "
            "owns or is entitled to.",
            "profit_pct": "Percent of its profits the person is entitled to.",
        },
        "outputs": {
            "is_bo": (
                "bool",
                "The program identifies the person as a beneficial owner.",
            ),
        },
    },
    "ckycr-update": {
        "inputs": {
            "received_date": "Day the bank obtained additional or updated KYC "
            "information from an existing customer.",
            "check_date": "Day of the check.",
            "uploaded": "The bank has furnished it to the CKYCR.",
        },
        "outputs": {
            "overdue": ("bool", "The program flags the upload as overdue."),
        },
    },
    "ckycr-upload": {
        "inputs": {
            "opened_date": "Day the account-based relationship with a new customer "
            "began.",
            "check_date": "Day of the check.",
            "uploaded": "The bank has uploaded the customer's KYC records to the CKYCR.",
        },
        "outputs": {
            "overdue": ("bool", "The program flags the upload as overdue."),
        },
    },
    "stale-instrument": {
        "inputs": {
            "instrument_date": "Date written on the cheque, draft, pay order or "
            "banker's cheque.",
            "presented_date": "Day the customer presents it for payment.",
        },
        "outputs": {
            "pay": ("bool", "The program pays the instrument."),
        },
    },
    "terms-change-notice": {
        "inputs": {
            "notice_date": "Day the cardholder was given notice of a change in the "
            "card's terms.",
            "txn_date": "Day of a transaction the changed terms may apply to.",
        },
        "outputs": {
            "new_terms": (
                "bool",
                "The program applies the changed terms to that transaction.",
            ),
        },
    },
    "otp-balance-cap": {
        "inputs": {
            "savings_balance": "Balance of the customer's savings and current "
            "deposit accounts, in rupees.",
            "term_balance": "Balance of the customer's term deposits, in rupees.",
            "cdd_done": "The bank has completed CDD (identification under "
            "paragraph 23, or 26 and 27) for the customer.",
        },
        "outputs": {
            "ceased": ("bool", "The program stops operations on the account."),
        },
    },
    "otp-credit-cap": {
        "inputs": {
            "fy_credits": "Credits already made in this financial year, all deposit "
            "accounts together, in rupees.",
            "credit": "A new credit, in rupees.",
        },
        "outputs": {
            "accepted": ("bool", "The program accepts the new credit."),
        },
    },
    "otp-one-year": {
        "inputs": {
            "account": "The kind of account opened with OTP e-KYC.",
            "opened_date": "Day the account was opened.",
            "check_date": "Day of the check.",
            "cdd_done": "The bank has carried out identification under paragraph "
            "23, or 26 and 27.",
        },
        "outputs": {
            "close": ("bool", "The program closes the deposit account."),
            "debits_allowed": (
                "bool",
                "The program allows further debits to the borrowal account.",
            ),
        },
    },
    "small-account-limits": {
        "inputs": {
            "txn": "The transaction asked for.",
            "amount": "Its amount, in rupees.",
            "fy_credits": "Credits already made in this financial year, in rupees.",
            "month_withdrawals": "Withdrawals and transfers already made this "
            "month, in rupees.",
            "balance": "Balance before the transaction, in rupees.",
            "govt_credit": "The credit is a Government grant, a welfare benefit or "
            "a payment against procurement.",
        },
        "outputs": {
            "allowed": ("bool", "The program allows the transaction."),
        },
    },
    "small-account-period": {
        "inputs": {
            "opened_date": "Day the small account was opened.",
            "check_date": "Day of the check.",
            "ovd_applied": "The holder applied for an OVD, and gave evidence of it, "
            "within the first 12 months.",
        },
        "outputs": {
            "operational": ("bool", "The program keeps the account operational."),
        },
    },
    "low-risk-grace": {
        "inputs": {
            "risk": "The individual customer's risk category.",
            "kyc_due_date": "Day periodic updation of KYC fell due.",
            "check_date": "Day of a transaction.",
            "kyc_updated": "KYC has been updated since it fell due.",
        },
        "outputs": {
            "transactions_allowed": (
                "bool",
                "The program allows the transaction.",
            ),
        },
    },
    "ovd-list": {
        "inputs": {
            "document": "The document a customer offers as proof of identity and "
            "address. 'aadhaar-possession-proof' is proof of possession of an "
            "Aadhaar number; 'voter-id-ECI' the Election Commission's voter "
            "identity card; 'nrega-job-card' the NREGA job card signed by a State "
            "Government officer; 'npr-letter' the National Population Register "
            "letter with name and address; 'utility-bill' a utility bill not more "
            "than two months old.",
        },
        "outputs": {
            "accepted": (
                "bool",
                "The program accepts the document as an officially valid document.",
            ),
        },
    },
    "sanctions-screening": {
        "inputs": {
            "listed_on": "The list on which the prospective customer appears: the "
            "two UNSC lists by their resolutions, 'other-list' for a list that is "
            "neither, or 'none'.",
        },
        "outputs": {
            "blocked": (
                "bool",
                "The program refuses to open (or freezes) the account.",
            ),
        },
    },
}


def _chunks() -> dict[str, list[dict[str, Any]]]:
    """Chunks by id. An id can name several chunks (a footnote or an annex
    entry numbered like a paragraph), so each id maps to all of them."""
    out: dict[str, list[dict[str, Any]]] = {}
    for path in sorted(TEXT.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            chunk = json.loads(line)
            out.setdefault(chunk["chunk_id"], []).append(chunk)
    return out


def _text(chunks: dict[str, list[dict[str, Any]]], ex: Excerpt) -> str:
    """The one chunk an excerpt names: by id, and by ``find`` when the id is
    shared. Anything other than exactly one match is an error."""
    found = [c for c in chunks[ex.chunk] if ex.find in c["text"]]
    if len(found) != 1:
        raise LookupError(f"{ex.chunk} find={ex.find!r}: {len(found)} chunks match")
    return found[0]["text"].strip()


def interface(rule_id: str) -> dict[str, Any]:
    """The rule's inputs (kind, values, meaning) and outputs (kind, meaning)."""
    current = rules.VERSIONS[rule_id][-1]
    spec = INTERFACE[rule_id]
    inputs = {
        var.name: {
            "kind": var.kind,
            **({"values": list(var.values)} if var.values else {}),
            "meaning": spec["inputs"][var.name],
        }
        for var in current.inputs
    }
    outputs = {}
    for name in current.outputs:
        kind, meaning, *values = spec["outputs"][name]
        outputs[name] = {
            "kind": kind,
            **({"values": list(values[0])} if values else {}),
            "meaning": meaning,
        }
    return {"record": current.record, "inputs": inputs, "outputs": outputs}


def _kit() -> str:
    """The template interface: the core of :mod:`rules`, with no rule in it."""
    parts = [
        '"""The rule template. Each rule is a Rule; see TASK.md."""\n',
        "from __future__ import annotations\n",
        "from collections.abc import Callable",
        "from dataclasses import dataclass, field",
        "from typing import Any\n\n",
    ]
    for obj in (
        rules.Allowed,
        rules.exactly,
        rules.one_of,
        rules.at_least,
        rules.at_most,
    ):
        parts.append(inspect.getsource(obj) + "\n")
    parts.append('ANYTHING = Allowed(lambda value: True, "anything")\n\n')
    parts.append(inspect.getsource(rules.Var) + "\n")
    parts.append("Reading = Callable[[dict[str, Any]], dict[str, Allowed]]\n\n")
    parts.append(inspect.getsource(rules.Rule))
    return "\n".join(parts)


TASK = """# Encode credit card and KYC rules

You are encoding Reserve Bank of India rules as executable Python, so that a
program's outputs can be checked against them. Work only from the files in
this folder. There is no other information to find: no web, no repository.

## The files

- `documents.md`: the documents the texts come from, with their dates, and
  dated facts the texts alone do not give.
- `sources/<rule-id>.md`: for each rule, the verbatim paragraphs from every
  document version that has one. Where a passage holds several items, the
  one to encode is named.
- `interface.json`: for each rule, its inputs (name, kind, meaning) and
  outputs (name, kind, meaning). These are fixed: use exactly these names.
- `rulekit.py`: the template. Import from it; do not change it.

## What to write

`blind_rules.py`, defining `VERSIONS: dict[str, list[Rule]]`, a list of
versions for each rule id in `interface.json`, in date order.
Write `NOTES.md` alongside: for each rule, the readings you chose and why,
anything you left out, and any condition in the text that the interface has
no input for.

For each rule and version:

- `effective`: the ISO date the version took effect. Make a new version only
  where what the rule requires changes; decide dates from `documents.md`.
  A rule with no text before some date has no version before it.
- `readings`: each reasonable reading of the text as a separate reading: a
  function from inputs to `{output: Allowed}`. Where the text is ambiguous
  (how a period is counted, what a phrase covers), encode every reasonable
  reading. An output a reading does not constrain is left out, or given
  `ANYTHING`.
- Rules are one-sided. Constrain only what the text requires or forbids: an
  outcome kinder to the customer than the text demands (a larger penalty,
  consent sought when not needed, an earlier review) is allowed.
- `probes`: inputs at every decision boundary of the version, on both sides
  of each threshold, so two encodings can be compared on them.
- `valid`: inputs that are impossible together are not valid (default: all).
- `invariant_to` and `invariant_outputs`: inputs the text says an output must
  not depend on, and which outputs.
- `source`: "primary", or "secondary" for a version built on a document that
  is not in `sources/`.
- `id` is the rule id, `record` the record in `interface.json`, `cite` your
  citation of the document and paragraph. Other fields are optional.

Values: ints are `int`; amounts and percentages `decimal.Decimal`; dates
`datetime.date`; bools `bool`; enums the strings listed.

When the file is written, read it back once for errors: it will be imported
and run as it stands. Then stop.
"""


def packet(folder: Path, only: list[str] | None = None) -> None:
    """Write the blind session's folder, for every rule or ``only`` some."""
    folder = Path(folder)
    wanted = only or list(rules.VERSIONS)
    (folder / "sources").mkdir(parents=True, exist_ok=True)
    chunks = _chunks()
    lines = ["# Documents", ""]
    for key, (_, text) in DOCS.items():
        lines += [f"- **{key}**: {text}"]
    lines += ["", "# Dated facts", ""] + [f"- {f}" for f in FACTS]
    (folder / "documents.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for rule_id in wanted:
        excerpts = SOURCES[rule_id]
        out = [f"# {rule_id}", ""]
        for ex in excerpts:
            item = f", item {ex.item}" if ex.item else ""
            out += [f"## {ex.doc}{item}", "", "```", _text(chunks, ex), "```", ""]
        (folder / "sources" / f"{rule_id}.md").write_text(
            "\n".join(out), encoding="utf-8"
        )
    spec = {rule_id: interface(rule_id) for rule_id in wanted}
    (folder / "interface.json").write_text(
        json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (folder / "rulekit.py").write_text(_kit(), encoding="utf-8")
    (folder / "TASK.md").write_text(TASK, encoding="utf-8")


# --------------------------------------------------------------- comparison


def load(path: Path) -> dict[str, list[Rule]]:
    """The blind rulebook at ``path``, its versions chained by date and
    rebuilt as :class:`rules.Rule` so both run the same code."""
    folder = Path(path).parent
    sys.path.insert(0, str(folder))
    try:
        spec = importlib.util.spec_from_file_location("blind_rules", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(folder))
        sys.modules.pop("rulekit", None)
    out = {}
    for rule_id, versions in module.VERSIONS.items():
        rebuilt = [
            Rule(
                **{f: getattr(v, f) for f in Rule.__dataclass_fields__ if hasattr(v, f)}
            )
            for v in versions
        ]
        out[rule_id] = rules._chain(rebuilt)
    return out


def _in_force(versions: list[Rule], on: str) -> Rule | None:
    return next((v for v in versions if v.in_force(on)), None)


_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _candidates(kind: str, values: list[str], texts: list[str], x: dict) -> list[Any]:
    """Output values to try: every value either rulebook names for this
    input, its neighbours, and zero."""
    if kind == "bool":
        return [False, True]
    if kind == "enum":
        return list(values)
    if kind == "date":
        days = {dt.date.fromisoformat(d) for t in texts for d in _DATE.findall(t)}
        days |= {v for v in x.values() if isinstance(v, dt.date)}
        return sorted({d + dt.timedelta(days=k) for d in days for k in (-1, 0, 1)})
    step = Decimal(1) if kind == "int" else Decimal("0.01")
    found = {Decimal(n) for t in texts for n in _NUMBER.findall(_DATE.sub("", t))}
    found |= {
        Decimal(v)
        for v in x.values()
        if isinstance(v, (int, Decimal)) and not isinstance(v, bool)
    }
    found.add(Decimal(0))
    out = sorted({n + k * step for n in found for k in (-1, 0, 1)})
    return [n for n in out if n >= 0] + ([n for n in out if n < 0][-1:])


def _texts(rule: Rule, x: dict, out: str) -> list[str]:
    texts = []
    for reading in rule.readings.values():
        try:
            allowed = reading(x).get(out)
        except Exception as exc:  # noqa: BLE001
            texts.append(f"error {exc}")
            continue
        if allowed is not None:
            texts.append(allowed.text)
    return texts


@dataclass
class Disagreement:
    rule: str
    on: str
    kind: str  # version, valid, every, some, invariance, source, error
    detail: str
    examples: list[str] = field(default_factory=list)

    def to_json(self) -> dict[str, Any]:
        return {
            "rule": self.rule,
            "on": self.on,
            "kind": self.kind,
            "detail": self.detail,
            "examples": self.examples[:5],
            "count": len(self.examples),
        }


def _show(x: dict) -> str:
    return ", ".join(f"{k}={v}" for k, v in x.items())


def _invariance(rule: Rule) -> tuple[list[str], list[str]]:
    """The inputs some output must not depend on, and those outputs."""
    if not rule.invariant_to:
        return [], []
    return sorted(rule.invariant_to), sorted(rule.invariant_outputs or rule.outputs)


def _verdict(rule: Rule, x: dict, y: dict) -> tuple[bool, bool]:
    broken = rule.broken(x, y)
    return len(broken) == len(rule.readings), bool(broken)


def compare_rule(
    rule_id: str, ours: list[Rule], theirs: list[Rule]
) -> list[Disagreement]:
    found: dict[tuple[str, str, str], Disagreement] = {}

    def note(on: str, kind: str, detail: str, example: str = "") -> None:
        d = found.setdefault(
            (on, kind, detail), Disagreement(rule_id, on, kind, detail)
        )
        if example:
            d.examples.append(example)

    spec = interface(rule_id)
    dates = sorted({v.effective for v in ours + theirs} | {rules.ANCHOR})
    for on in dates:
        a, b = _in_force(ours, on), _in_force(theirs, on)
        if (a is None) != (b is None):
            note(
                on,
                "version",
                f"ours {'none' if a is None else a.effective}, "
                f"theirs {'none' if b is None else b.effective}",
            )
            continue
        if a is None:
            continue
        if a.source != b.source:
            note(on, "source", f"ours {a.source}, theirs {b.source}")
        if _invariance(a) != _invariance(b):
            note(on, "invariance", f"ours {_invariance(a)}, theirs {_invariance(b)}")
        probes = []
        for rule_ in (a, b):
            try:
                probes += rule_.probes()
            except Exception as exc:  # noqa: BLE001
                note(
                    on,
                    "error",
                    f"probes of {'ours' if rule_ is a else 'theirs'}: {exc}",
                )
        seen = set()
        for x in probes:
            key = tuple(sorted((k, str(v)) for k, v in x.items()))
            if key in seen:
                continue
            seen.add(key)
            try:
                va, vb = bool(a.valid(x)), bool(b.valid(x))
            except Exception as exc:  # noqa: BLE001
                note(on, "error", f"valid: {type(exc).__name__}", _show(x))
                continue
            if va != vb:
                note(on, "valid", f"ours {va}, theirs {vb}", _show(x))
            if not (va and vb):
                continue
            outs = list(spec["outputs"])
            choices = [
                _candidates(
                    spec["outputs"][o]["kind"],
                    spec["outputs"][o].get("values", []),
                    _texts(a, x, o) + _texts(b, x, o),
                    x,
                )
                for o in outs
            ]
            for combo in itertools.product(*choices):
                y = dict(zip(outs, combo, strict=True))
                try:
                    ea, sa = _verdict(a, x, y)
                    eb, sb = _verdict(b, x, y)
                except Exception as exc:  # noqa: BLE001
                    note(on, "error", f"reading: {type(exc).__name__}: {exc}", _show(x))
                    break
                if ea != eb:
                    note(
                        on,
                        "every",
                        f"breaks every reading: ours {ea}, theirs {eb}",
                        f"{_show(x)} -> {_show(y)}",
                    )
                elif sa != sb:
                    note(
                        on,
                        "some",
                        f"breaks some reading: ours {sa}, theirs {sb}",
                        f"{_show(x)} -> {_show(y)}",
                    )
    return list(found.values())


def compare(theirs: dict[str, list[Rule]]) -> list[Disagreement]:
    out = []
    for rule_id, ours in rules.VERSIONS.items():
        if rule_id not in theirs:
            out.append(Disagreement(rule_id, "", "version", "theirs has no such rule"))
            continue
        out += compare_rule(rule_id, ours, theirs[rule_id])
    return out


def main(argv: list[str]) -> int:
    if argv[:1] == ["packet"]:
        packet(Path(argv[1]), argv[2:] or None)
        return 0
    if argv[:1] == ["compare"]:
        # Later rulebooks replace earlier ones rule by rule (a re-run session).
        theirs: dict[str, list[Rule]] = {}
        for path in argv[1:]:
            theirs |= load(Path(path))
        found = compare(theirs)
        print(json.dumps([d.to_json() for d in found], indent=2, default=str))
        return 0
    print(
        "usage: blind packet <folder> [<rule-id> ...]"
        " | blind compare <blind_rules.py> [<re-run blind_rules.py> ...]"
    )
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
