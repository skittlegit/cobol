from itertools import product

from rulekit import Rule, Var, exactly

ACTIVITIES = (
    "financial_transaction",
    "general_enquiry",
    "statement_generation",
    "pin_change",
    "transaction_controls_change",
    "complaint",
    "other_process",
)
NAMED = ("statement_generation", "pin_change", "transaction_controls_change")
CONTACTS = ("general_enquiry", "complaint")


def reading(any_transaction, contact_is_process, call_for_other_process_counts):
    def read(x):
        activity = x["activity"]
        by_cardholder = x["initiated_by_cardholder"]
        by_call = x["via_customer_care_call"]
        if activity == "financial_transaction":
            counted = by_cardholder or any_transaction
        elif not by_cardholder:
            counted = False
        elif activity in NAMED:
            counted = True  # also by call: a reason "cited above"
        elif activity in CONTACTS:
            counted = contact_is_process and not by_call
        else:
            counted = call_for_other_process_counts or not by_call
        return {"counted_as_use": exactly(counted)}

    return read


TRANSACTIONS = {
    "every financial transaction counts": True,
    "only the cardholder's own transactions count": False,
}
PROCESSES = {
    "an enquiry or complaint not made by call is a process": True,
    "an enquiry or complaint is not a process": False,
}
CALLS = {
    "'cited above' covers a call for any process": True,
    "'cited above' covers only calls for the named processes": False,
}


def probes():
    return [
        {
            "activity": activity,
            "initiated_by_cardholder": by_cardholder,
            "via_customer_care_call": by_call,
        }
        for activity, by_cardholder, by_call in product(
            ACTIVITIES, (True, False), (True, False)
        )
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="card-use",
        record="20#4",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 20, Explanation"
        ),
        effective="2025-11-28",
        inputs=(
            Var("activity", "enum", ACTIVITIES),
            Var("initiated_by_cardholder", "bool"),
            Var("via_customer_care_call", "bool"),
        ),
        outputs=("counted_as_use",),
        readings={
            f"{t}; {p}; {c}": reading(TRANSACTIONS[t], PROCESSES[p], CALLS[c])
            for t, p, c in product(TRANSACTIONS, PROCESSES, CALLS)
        },
        probes=probes,
        source="primary",
        notes=(
            "Encodes 20#4 and 20#5. A process the cardholder did not initiate, such "
            "as the issuer's own monthly statement, is not use under any reading: "
            "'initiated by the cardholder' is an express limit."
        ),
    )
]
