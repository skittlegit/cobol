"""Turns a case in the names of ours.json into the same case in theirs.json.

Written by a session (its own copy is under ``sessions/``) and corrected after
the first score at the two places marked "Corrected"; see docs/tasks/A21.md."""

from datetime import date, timedelta
from decimal import Decimal

ZERO = Decimal("0")

# Where they have dates and we have a count of days, the count starts here (a Monday).
START = date(2026, 1, 5)


def _after(days):
    return START + timedelta(days=days)


# --- card-activation -------------------------------------------------------

def _activation_request_x(x):
    # They have no way to say that consent was already sought (or given) before
    # the day of the check, so only the not-yet-sought case can be said.
    if x["consent_sought"] or x["consent"]:
        return None
    return {
        "issue_date": START,
        "check_date": _after(x["days_since_issue"]),
        "activated": x["activated"],
    }


def _inactivated_closure_x(x):
    # Their rule starts from confirmation having been sought.
    if not x["consent_sought"]:
        return None
    # They cannot say that the card was activated other than by that consent.
    if x["activated"] and not x["consent"]:
        return None
    return {
        "consent_received": x["consent"],
        # We only know "renewed or replaced" or not: a renewal on expiry stands
        # for the first, a first card for the second.
        "issue_type": "renewal_on_expiry" if x["renewed"] else "first_card",
        "dues_unpaid": x["dues"],
    }


def _inactivated_closure_y(x, y):
    # customer_intimated is never determined by ours.
    out = {"closure_cost": y["closure_charge"]}
    if y["close"]:
        out["account_closed"] = True
        out["working_days_to_close"] = x["working_days_since_sought"]
    elif x["working_days_since_sought"] > 7:
        # Still open when the seven working days have run out. Corrected: on the
        # seventh day itself the card can still be closed in time.
        out["account_closed"] = False
        out["working_days_to_close"] = 0
    # Otherwise the card is open on a day inside the seven working days. Ours
    # does not say whether it is closed later in that time, so nothing is said.
    return out


# --- closure-penalty -------------------------------------------------------

def _closure_penalty_x(x):
    # We have counts, they have the last day allowed, so a calendar with our
    # counts is built. The counted days are those after the day of the request,
    # up to and including the day of the check. Corrected: our counts fit more
    # than one calendar, and ours asks for the least delay any of them gives, so
    # the request is on the one of seven days that puts the last day latest.
    cases = [c for shift in range(7) if (c := _closure_on(x, shift))]
    return min(
        cases,
        key=lambda c: max((c["closure_date"] - c["closure_due_date"]).days, 0),
        default=None,
    )


def _closure_on(x, shift):
    elapsed = x["elapsed_days"]
    request = _after(shift)
    weekend = sum(
        (request + timedelta(days=n)).weekday() >= 5 for n in range(1, elapsed + 1)
    )
    if weekend != x["weekend_days"]:
        return None  # this calendar does not have these counts
    if x["holiday_days"] > elapsed - weekend:
        return None  # more holidays than weekdays

    # We do not say where the holidays fall. They are put on the first weekdays
    # after the request, where they count towards the time allowed.
    holidays = x["holiday_days"]
    working = 0
    due = request
    while working < 7:
        due += timedelta(days=1)
        if due.weekday() >= 5:
            continue
        if holidays:
            holidays -= 1
            continue
        working += 1
    return {
        # No days are excluded for clearing dues: ours does not give any.
        "closure_due_date": due,
        # The card is still open, so this is the day of the computation.
        "closure_date": request + timedelta(days=elapsed),
        "dues_unpaid": x["outstanding"],
    }


# --- dormant-closure -------------------------------------------------------

def _unused_start_x(x):
    # They cannot say that the cardholder was already intimated earlier.
    if x["intimated"]:
        return None
    return {
        # We have one day of last use. It is taken as a transaction, with no
        # later process or call by the cardholder.
        "last_transaction_date": x["last_used"],
        "last_cardholder_process_date": x["last_used"],
        "last_other_call_date": x["last_used"],
        "check_date": x["check_date"],
    }


def _unused_start_y(x, y):
    if y["intimate"] and y["close"]:
        # Both on one day: ours does not say which came first.
        return {"closure_process_started": True}
    if y["intimate"]:
        # Sending the intimation sets the process going; closing comes after.
        return {"closure_process_started": True, "intimation": "before_start"}
    return {"closure_process_started": y["close"], "intimation": "not_sent"}


def _inactive_closure_x(x):
    # Only their intimation date tells whether there was an intimation, and it
    # has to be a date: a card without an intimation cannot be said.
    if not x["intimated"]:
        return None
    intimation = x["check_date"] - timedelta(days=x["days_since_intimation"])
    return {
        "last_use_date": x["last_used"],
        "intimation_date": intimation,
        "reply_received": x["reply"],
        # We do not give the day of the reply. The ordinary reply is one that
        # came in time, so it is put on the day of the intimation. Without a
        # reply the date is a filler, the day after the check: none came by then.
        "reply_date": (
            intimation if x["reply"] else x["check_date"] + timedelta(days=1)
        ),
        "outstanding_dues": x["dues"],
        "as_of_date": x["check_date"],
    }


# --- interest --------------------------------------------------------------

def _interest_base(interest, rate_pct, amounts):
    """The amount on which `interest` was charged at `rate_pct` percent.

    Interest rounded to 0.01 fits a small range of amounts. If one of the
    case's own `amounts` fits, that is the one.
    """
    if rate_pct == 0:
        return {}  # any amount gives the same interest
    for amount in amounts:
        if abs(amount * rate_pct / 100 - interest) < Decimal("0.01"):
            return {"interest_base": amount}
    return {"interest_base": (interest * 100 / rate_pct).quantize(Decimal("0.01"))}


# Ours gives no rate for no-capitalisation. This is the one in the illustration
# in the rule's own text: "a rate of 2% per month".
ILLUSTRATION_RATE_PCT = Decimal("2")


def _no_capitalisation_y(x, y):
    return _interest_base(
        y["interest"],
        ILLUSTRATION_RATE_PCT,
        [x["balance"], x["balance"] + x["unpaid_charges"]],
    )


def _interest_base_y(x, y):
    net = x["outstanding"] - x["payments"] - x["refunds"] - x["reversals"]
    return _interest_base(
        y["interest"], x["rate_pct"], [max(net, ZERO), x["outstanding"]]
    )


# --- late-charge -----------------------------------------------------------

def _late_charge_base_x(x):
    if x["outstanding"] > x["total_due"]:
        return None  # more unpaid than was due: no payment gives that
    return {
        "total_amount_due": x["total_due"],
        # What is no longer outstanding is taken as paid, not refunded or reversed.
        "payments_credited": x["total_due"] - x["outstanding"],
        "refunds_credited": ZERO,
        "reversals_credited": ZERO,
        # Ours does not mention any unpaid charges in the amount.
        "unpaid_taxes_levies_charges": ZERO,
    }


ADAPTERS = {
    "card-activation": [
        {
            "rule": "activation-consent-request",
            "x": _activation_request_x,
            "y": lambda x, y: {"otp_consent_sought": y["seek_consent"]},
        },
        {
            "rule": "inactivated-card-closure",
            "x": _inactivated_closure_x,
            "y": _inactivated_closure_y,
        },
    ],
    "unsolicited-penalty": [
        {
            "rule": "unsolicited-card-penalty",
            "x": lambda x: {
                # Ours covers a card issued or upgraded; an issued one is used.
                "issue_type": "first_card",
                # Unsolicited, activated and without consent, as ours says.
                "request_form": "none",
                "activated": True,
                "consent": "none",
                "charges_billed": x["charges"],
            },
            "y": lambda x, y: {
                "charges_reversed": y["reversed"],
                "penalty": y["penalty"],
            },
        },
    ],
    "over-limit-consent": [
        {
            "rule": "overlimit-use",
            "x": lambda x: {
                "credit_limit": x["credit_limit"],
                # We only have the balance after the transaction. The card is
                # taken as unused before, so the transaction makes all of it.
                "used_before": ZERO,
                "interest_and_charges": ZERO,
                "transaction_amount": x["projected_balance"],
                # Our consent is there when the program decides on posting.
                "overlimit_consent": (
                    "explicit_before_transaction" if x["consent"] else "none"
                ),
            },
            # overlimit_charge is not determined by ours.
            "y": lambda x, y: {"transaction_approved": y["posted"]},
        },
    ],
    "closure-penalty": [
        {
            "rule": "closure-delay-penalty",
            "x": _closure_penalty_x,
            "y": lambda x, y: {"penalty": y["penalty"]},
        },
    ],
    "dormant-closure": [
        {
            "rule": "unused-card-closure-start",
            "x": _unused_start_x,
            "y": _unused_start_y,
        },
        {
            "rule": "inactive-card-closure",
            "x": _inactive_closure_x,
            "y": lambda x, y: {"account_closed": y["close"]},
        },
    ],
    "no-capitalisation": [
        {
            "rule": "interest-base",
            "x": lambda x: {
                # Their total includes the unpaid charges; our balance does not.
                "total_amount_due": x["balance"] + x["unpaid_charges"],
                # Nothing credited: our balance is what is outstanding.
                "payments_credited": ZERO,
                "refunds_credited": ZERO,
                "reversals_credited": ZERO,
                "unpaid_taxes_levies_charges": x["unpaid_charges"],
            },
            "y": _no_capitalisation_y,
        },
    ],
    "late-charge": [
        {
            "rule": "late-charge-levy",
            "x": lambda x: {
                "payment_due_date": START,
                "as_of_date": _after(x["days_past_due"]),
                # Past due: something is unpaid and the due date has gone by.
                "account_past_due": x["outstanding"] > 0 and x["days_past_due"] > 0,
            },
            "y": lambda x, y: {"late_charge_levied": y["charge"] > 0},
        },
        {
            "rule": "late-charge-base",
            "x": _late_charge_base_x,
            # Ours gives the charge but no rate or scale, so the amount it was
            # levied on is not determined.
            "y": lambda x, y: {},
        },
    ],
    "interest-base": [
        {
            "rule": "interest-base",
            "x": lambda x: {
                "total_amount_due": x["outstanding"],
                "payments_credited": x["payments"],
                "refunds_credited": x["refunds"],
                "reversals_credited": x["reversals"],
                # Ours does not mention any unpaid charges in the amount.
                "unpaid_taxes_levies_charges": ZERO,
            },
            "y": _interest_base_y,
        },
    ],
    "charge-change-notice": [
        {
            "rule": "charge-change-effect",
            "x": lambda x: {"notice_date": x["notice_date"]},
            # The day of the transaction is the day we know the program applied
            # the changed charge. change_date is what the issuer set, not what
            # the program did. If the charge was not applied to the transaction,
            # ours does not say from which day it was.
            "y": lambda x, y: (
                {"effective_date": x["txn_date"]} if y["new_charge"] else {}
            ),
        },
    ],
    "interest-free-period": [
        {
            "rule": "payment-window",
            "x": lambda x: {
                "statement_sent_date": x["statement_date"],
                # An ordinary card: no business liability, no agreed date. The
                # date is a filler, as one has to be given: an agreed date is
                # taken to matter only for a card with business liability.
                "entity_fully_liable": False,
                "agreed_due_date": x["statement_date"],
            },
            "y": lambda x, y: {"payment_due_date": y["due_date"]},
        },
    ],
    # bill-protest-response decides on which day the explanation is given. Ours
    # decides whether an open complaint is flagged as late, which none of their
    # outputs can say.
    "bill-dispute": [],
    "refund-cutoff": [
        {
            "rule": "credit-consent-need",
            "x": lambda x: {
                "credit_amount": x["refund"],
                "credit_limit": x["credit_limit"],
                # Ours covers refunds, failed and reversed transactions alike.
                "credit_source": "refund",
                # The ordinary case of the rule: the transaction was paid for.
                "payment_already_made": True,
            },
            "y": lambda x, y: {"consent_sought": y["consent_required"]},
        },
        {
            "rule": "refund-consent",
            "x": lambda x: {
                # As above: a refund, for a transaction already paid.
                "credit_origin": "refund",
                "credit_amount": x["refund"],
                "credit_limit": x["credit_limit"],
                "transaction_paid": True,
                # The issuer would adjust it; no payout was asked for.
                "bank_reversal_requested": False,
            },
            "y": lambda x, y: {"consent_sought": y["consent_required"]},
        },
    ],
    "total-amount-due": [
        {
            "rule": "total-amount-due",
            "x": lambda x: {
                "amount_payable": x["debits"],
                "credit_received": x["credits"],
            },
            "y": lambda x, y: {"total_amount_due": y["tad"]},
        },
        {
            "rule": "refund-in-bill",
            "x": lambda x: {
                # Our credits are taken as one refund. Ours gives no dates, only
                # that the credit came during the cycle: purchase and refund are
                # both put inside it, before the bill.
                "cycle_start_date": START,
                "purchase_date": _after(5),
                "refund_date": _after(10),
                "bill_date": _after(30),
                "refund_amount": x["credits"],
                "net_debits": x["debits"],
                # Not yet billed, so not yet paid.
                "transaction_paid": False,
                # An ordinary card: no business liability, no agreed timeframe.
                "liability_with_business": False,
                "timeframe_agreed": False,
            },
            "y": lambda x, y: {"total_amount_due": y["tad"]},
        },
    ],
    "grievance-ombudsman": [
        {
            "rule": "ombudsman-access",
            "x": lambda x: {
                "issuer_approached": True,
                "complaint_date": x["complaint_date"],
                # "No satisfactory response" is taken as no response at all, the
                # case in which the days since the complaint count.
                "issuer_responded": False,
                # A filler, the day after the check: no response by then.
                "response_date": x["check_date"] + timedelta(days=1),
                "issuer_decision": "no_decision",
                "customer_satisfied": False,
                "as_of_date": x["check_date"],
            },
            "y": lambda x, y: {"ombudsman_open": y["eligible"]},
        },
    ],
    "cic-update": [
        # Only the "hold" part of ours is matched. default-status-update decides
        # whether and when the status is updated; ours decides whether a status
        # that is not updated is flagged as late, which they cannot say.
        {
            "rule": "default-reporting",
            "x": lambda x: {
                # Ours is not about the steps before reporting: all were taken.
                "procedure_board_approved": True,
                "procedure_followed": True,
                "cardholder_intimated": True,
                "intimation_date": START,
                "dispute_raised": x["dispute_open"],
                # Our dispute is pending, or there is none.
                "dispute_settled": False,
                # A filler: it has no meaning while no dispute is settled.
                "dispute_settlement_date": START,
            },
            # Any action but "hold" leaves the default disclosed. The day it was
            # released is not determined by ours.
            "y": lambda x, y: {"default_reported": y["action"] != "hold"},
        },
    ],
    "terms-change-notice": [
        {
            "rule": "terms-change-notice",
            "x": lambda x: {
                "terms_altered": True,
                # The day of the transaction is the day we ask about the changed
                # terms applying.
                "change_effective_date": x["txn_date"],
            },
            # If the changed terms were not applied to the transaction, that day
            # was not their effective date and ours says nothing here.
            "y": lambda x, y: (
                {"notice_given": True, "notice_date": x["notice_date"]}
                if y["new_terms"]
                else {}
            ),
        },
        {
            "rule": "terms-deemed-acceptance",
            "x": lambda x: {
                "notice_given": True,
                "notice_date": x["notice_date"],
                # Ours does not mention a withdrawal: the cardholder stayed.
                "withdrawn": False,
                # A filler, the day after the transaction: not withdrawn by then.
                "withdrawal_date": x["txn_date"] + timedelta(days=1),
                "as_of_date": x["txn_date"],
            },
            "y": lambda x, y: {"deemed_accepted": y["new_terms"]},
        },
    ],
}
