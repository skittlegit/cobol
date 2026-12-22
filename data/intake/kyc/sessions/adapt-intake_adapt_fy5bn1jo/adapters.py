"""Turn a case in our names (ours.json) into the same case in theirs (theirs.json).

Every input is given a value of its kind, never None. Where their date would be
absent because the thing has not happened, it is a day after our check_date, so
that it has not happened by then. Where our output does not settle one of
theirs, `y` leaves it out; it may return an empty dict.
"""

from datetime import date, timedelta
from decimal import Decimal

START = date(2026, 1, 5)
ZERO = Decimal("0")

DOCUMENTS = {
    "passport": "passport",
    "driving-licence": "driving_licence",
    "aadhaar-possession-proof": "aadhaar_possession_proof",
    "voter-id-ECI": "voter_identity_card",
    "nrega-job-card": "nrega_job_card",
    "npr-letter": "national_population_register_letter",
    "utility-bill": "utility_bill",
    "pan-card": "pan_card",
    # They have no name for these two.
    "ration-card": "other",
    "bank-statement": "other",
}


def _not_yet(x):
    """The day after the later of opened_date and check_date: a thing dated then
    has not happened by the check."""
    return max(x["opened_date"], x["check_date"]) + timedelta(days=1)


def _no_ovd_in_time(x):
    """A day after check_date and after the first 12 months from opening, which
    are never more than 366 days."""
    return max(_not_yet(x), x["opened_date"] + timedelta(days=367))


def _sanctions_x(x):
    # "other-list" may or may not be the 2007 Order schedules, which they ask
    # about by name, and they have no name for any further list.
    if x["listed_on"] == "other-list":
        return None
    return {
        "on_isil_al_qaida_list":
            x["listed_on"] == "UNSC-ISIL-Daesh-AlQaida-1267-1989-2253",
        "on_taliban_list": x["listed_on"] == "UNSC-Taliban-1988",
        # Ours names one list only, so the customer is not on this one.
        "on_2007_order_schedules": False,
    }


def _otp_credit_x(x):
    # Their rule also applies the Rupees One Lakh balance limit, which ours
    # leaves out. A larger single credit passes that limit from any opening
    # balance, so the case cannot be put to them on yearly credits alone.
    if x["credit"] > Decimal("100000"):
        return None
    return {
        # Ours is about accounts opened with OTP e-KYC, which is done
        # non-face-to-face, and not yet identified in any other way.
        "opened_with_otp_ekyc": True,
        "opened_non_face_to_face": True,
        "later_identification": "none",
        # Not given by ours: nil, so that the balance limit plays no part.
        "aggregate_balance_before": ZERO,
        "year_credits_before": x["fy_credits"],
        "credit_amount": x["credit"],
    }


def _small_credit_x(x):
    # Their rule covers credits only, and cannot say that a credit is a
    # Government grant, welfare benefit or payment against procurement.
    if x["txn"] != "credit" or x["govt_credit"]:
        return None
    # They have no names for the balance or the month's withdrawals; see `y`.
    return {
        "is_small_account": True,
        "year_credits_before": x["fy_credits"],
        "credit_amount": x["amount"],
    }


ADAPTERS = {
    "kyc-periodic-updation": [
        {
            "rule": "kyc-updation-due",
            # They have no day of the check, so years_since_kyc has no place:
            # it would run from last_updation_date to a day they do not name.
            "x": lambda x: {
                "risk_category": x["risk"],
                # Not given by ours: some day before the last updation.
                "opening_date": date(2024, 1, 5),
                "last_updation_date": START,
            },
            # Ours says whether updation is due after so many years, which puts
            # the due date before or after a day but does not fix it.
            "y": lambda x, y: {},
        },
    ],
    "bo-partnership": [
        {
            "rule": "beneficial-owner",
            "x": lambda x: {
                "customer_type": "partnership_firm",
                "is_natural_person": True,
                "capital_pct": x["capital_pct"],
                "profits_pct": x["profit_pct"],
                # Not given by ours, which is about capital and profits only:
                # no other holding, control or position.
                "shares_pct": ZERO,
                "property_pct": ZERO,
                "can_appoint_majority_directors": False,
                "can_control_management_or_policy": False,
                "has_other_control": False,
                "is_senior_managing_official": False,
                # Not given by ours: nobody has been identified already.
                "owner_otherwise_identified": False,
            },
            "y": lambda x, y: {"is_beneficial_owner": y["is_bo"]},
        },
    ],
    "ckycr-update": [
        {
            "rule": "ckycr-furnish-update",
            # They have no names for check_date or for uploaded as an input.
            "x": lambda x: {
                "info_is_additional_or_updated": True,
                # Not given by ours: the first provision its text names.
                "obtained_under": "paragraph_65_clause_10",
                "info_obtained_date": x["received_date"],
                # Not given by ours: no other period notified, so the seven days
                # that both texts name.
                "notified_period_days": 7,
            },
            # Ours flags lateness on a day; it gives no day of furnishing. Not
            # uploaded by check_date does not mean never uploaded, either.
            "y": lambda x, y: {},
        },
    ],
    "ovd-list": [
        {
            "rule": "ovd-acceptance",
            "x": lambda x: {
                "document_type": DOCUMENTS[x["document"]],
                # Our meaning says so of the NREGA job card alone.
                "signed_by_state_officer": x["document"] == "nrega-job-card",
                # Our meaning says so of the NPR letter. Taken as true of the
                # others in their usual form, but a PAN card has no address.
                "has_name_and_address": x["document"] != "pan-card",
                # Not given by ours: the Aadhaar proof is in the usual form.
                "in_uidai_issued_form":
                    x["document"] == "aadhaar-possession-proof",
                # Not given by ours: no change of name.
                "name_changed_since_issue": False,
                "name_change_support": "none",
            },
            "y": lambda x, y: {"accepted_as_ovd": y["accepted"]},
        },
    ],
    "sanctions-screening": [
        {
            "rule": "sanctions-list-account",
            "x": _sanctions_x,
            "y": lambda x, y: {"account_allowed": not y["blocked"]},
        },
    ],
    "ckycr-upload": [
        {
            "rule": "ckycr-upload",
            # They have no names for check_date or for uploaded as an input.
            "x": lambda x: {
                # Not given by ours: an individual customer of a Scheduled
                # Commercial Bank.
                "customer_type": "individual",
                "is_scheduled_commercial_bank": True,
                "relationship_start_date": x["opened_date"],
                # Not given by ours: account opened as the relationship began.
                "opening_date": x["opened_date"],
                # Ours is about a new customer: nothing updated by check_date.
                "periodic_updation_date": _not_yet(x),
                "updated_info_received_date": _not_yet(x),
            },
            # Ours flags lateness on a day; it gives no day of upload. Not
            # uploaded by check_date does not mean never uploaded, either.
            "y": lambda x, y: {},
        },
    ],
    "stale-instrument": [
        {
            "rule": "instrument-payment",
            "x": lambda x: {
                # Ours does not say which of its four instruments: a cheque.
                "instrument_type": "cheque",
                "instrument_date": x["instrument_date"],
                "presentation_date": x["presented_date"],
            },
            "y": lambda x, y: {"payment_made": y["pay"]},
        },
    ],
    "otp-balance-cap": [
        {
            "rule": "otp-ekyc-operation",
            "x": lambda x: {
                # Ours is about accounts opened with OTP e-KYC, which is done
                # non-face-to-face.
                "opened_with_otp_ekyc": True,
                "opened_non_face_to_face": True,
                "account_type": "deposit",
                # Not given by ours: an account 30 days old, so that the one
                # year limit plays no part.
                "opening_date": START,
                "as_of_date": START + timedelta(days=30),
                "aggregate_balance": x["savings_balance"] + x["term_balance"],
                # Ours does not say which way CDD was done: paragraph 23.
                "later_identification":
                    "paragraph_23" if x["cdd_done"] else "none",
            },
            "y": lambda x, y: {"operation_allowed": not y["ceased"]},
        },
    ],
    "otp-credit-cap": [
        {
            "rule": "otp-ekyc-credit",
            "x": _otp_credit_x,
            "y": lambda x, y: {"credit_allowed": y["accepted"]},
        },
    ],
    "otp-one-year": [
        {
            "rule": "otp-ekyc-operation",
            "x": lambda x: {
                # Ours is about accounts opened with OTP e-KYC, which is done
                # non-face-to-face.
                "opened_with_otp_ekyc": True,
                "opened_non_face_to_face": True,
                "account_type": x["account"],
                "opening_date": x["opened_date"],
                "as_of_date": x["check_date"],
                # Not given by ours: nil, so that the balance limit plays no
                # part.
                "aggregate_balance": ZERO,
                # Ours does not say which way it was done: paragraph 23.
                "later_identification":
                    "paragraph_23" if x["cdd_done"] else "none",
            },
            # Each of our outputs speaks of one kind of account.
            "y": lambda x, y: {
                "operation_allowed":
                    (not y["close"]) if x["account"] == "deposit"
                    else y["debits_allowed"],
            },
        },
    ],
    "small-account-limits": [
        {
            "rule": "small-account-credit",
            "x": _small_credit_x,
            # Theirs answers for the year's credits alone. If ours allows the
            # credit, it passed that limit too. If ours refuses, the reason may
            # be the balance, so their answer is not settled.
            "y": lambda x, y: {"credit_allowed": True} if y["allowed"] else {},
        },
    ],
    "small-account-period": [
        {
            "rule": "small-account-operation",
            "x": lambda x: {
                "is_small_account": True,
                "opening_date": x["opened_date"],
                "as_of_date": x["check_date"],
                # Not given by ours: a holder who applied for an OVD in time
                # also asked for and got the extension; one who did not, did
                # neither.
                "extension_applied": x["ovd_applied"],
                "extension_granted": x["ovd_applied"],
                # Ours says only "within the first 12 months": the opening day,
                # which is in that period and never after check_date. If not
                # applied, a day after that period and after check_date.
                "ovd_application_date":
                    x["opened_date"] if x["ovd_applied"]
                    else _no_ovd_in_time(x),
                "ovd_evidence_date":
                    x["opened_date"] if x["ovd_applied"]
                    else _no_ovd_in_time(x),
                # Not given by ours: no notified period, not a prisoner, and so
                # no proof of address from a jail by check_date.
                "in_notified_period": False,
                "holder_is_prisoner": False,
                "jail_address_proof_date": _not_yet(x),
            },
            "y": lambda x, y: {"account_operational": y["operational"]},
        },
    ],
    "low-risk-grace": [
        {
            "rule": "kyc-overdue-treatment",
            "x": lambda x: {
                # Our meaning of risk says an individual customer.
                "is_individual": True,
                "risk_category": x["risk"],
                "updation_due_date": x["kyc_due_date"],
                "transaction_date": x["check_date"],
                "kyc_updated": x["kyc_updated"],
            },
            # Ours gives no last day for the updation: updation_deadline is
            # left out.
            "y": lambda x, y: {
                "transaction_allowed": y["transactions_allowed"],
            },
        },
    ],
}
