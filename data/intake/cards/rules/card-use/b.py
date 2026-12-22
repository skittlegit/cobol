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
NAMED_PROCESSES = ("statement_generation", "pin_change", "transaction_controls_change")
CONTACTS = ("general_enquiry", "complaint")

USE = {"counted_as_use": exactly(True)}
NOT_USE = {"counted_as_use": exactly(False)}


def _reading(wide, exhaustive, any_transaction=True):
    """wide: "any process ... etc." takes in every cardholder-initiated process,
        so an enquiry or complaint made other than by a call is use, and a call
        for an unnamed process is a call for a reason "cited above". Otherwise
        an enquiry or complaint is not a process, and the only calls that count
        are those for a transaction or one of the three named processes.
    exhaustive: only what the text lists is use. Otherwise the text is silent on
        whatever it neither lists nor excludes.
    any_transaction: a financial transaction is use whoever initiated it."""

    not_listed = NOT_USE if exhaustive else {}

    def reading(x):
        activity = x["activity"]
        by_cardholder = x["initiated_by_cardholder"]
        by_call = x["via_customer_care_call"]

        if activity == "financial_transaction":
            return USE if by_cardholder or any_transaction else not_listed
        if activity in CONTACTS:
            if by_call:
                return NOT_USE
            return USE if by_cardholder and wide else not_listed
        if by_call and activity not in NAMED_PROCESSES and not wide:
            return NOT_USE
        return USE if by_cardholder else not_listed

    return reading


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


VERSIONS = [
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
            "every_cardholder_process_counts_rest_unsaid": _reading(
                wide=True, exhaustive=False
            ),
            "every_cardholder_process_counts_and_nothing_else": _reading(
                wide=True, exhaustive=True
            ),
            "contacts_are_not_processes_and_only_named_calls_count_rest_unsaid": (
                _reading(wide=False, exhaustive=False)
            ),
            "contacts_are_not_processes_and_only_named_calls_count_nothing_else": (
                _reading(wide=False, exhaustive=True)
            ),
            "transactions_too_count_only_if_initiated_by_the_cardholder": _reading(
                wide=True, exhaustive=True, any_transaction=False
            ),
        },
        probes=probes,
        source="primary",
    )
]
