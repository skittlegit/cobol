from rulekit import ANYTHING, Rule, Var, exactly

from datetime import date, timedelta
from itertools import product

DECISIONS = ("accepted", "no_decision", "partly_rejected", "wholly_rejected")
REJECTIONS = ("partly_rejected", "wholly_rejected")


def make_reading(last_day, late_reply_cures, reply_must_decide, only_grounds):
    """One reading of paragraph 85.

    last_day: days after the filing date on which the 30-day period ends.
    late_reply_cures: a reply after the period ends the no-response ground.
    reply_must_decide: a reply with no decision does not stop the 30 days.
    only_grounds: the route is closed until one of the listed grounds exists.
    """

    def reading(x):
        if not x["issuer_approached"]:
            return {"ombudsman_open": exactly(False)}

        decision = x["issuer_decision"]
        period_end = x["complaint_date"] + timedelta(days=last_day)

        replied = x["issuer_responded"] and not (
            reply_must_decide and decision == "no_decision"
        )
        if replied:
            no_response = not late_reply_cures and x["response_date"] > period_end
        else:
            no_response = x["as_of_date"] > period_end

        rejected = decision in REJECTIONS
        # "response / resolution": any response counts here, decided or not.
        dissatisfied = x["issuer_responded"] and not x["customer_satisfied"]

        if no_response or rejected or dissatisfied:
            return {"ombudsman_open": exactly(True)}
        return {"ombudsman_open": exactly(False) if only_grounds else ANYTHING}

    return reading


COUNTS = (
    ("30 days counted from the day after filing", 30),
    ("30 days counted with the filing day as day 1", 29),
)
LATE = (
    ("a missed 30 days stays a ground after a late response", False),
    ("a late response ends the no-response ground", True),
)
REPLY = (
    ("any reply is a response", False),
    ("only a reply that decides the complaint stops the 30 days", True),
)
SCOPE = (
    ("lodging is open only on the listed grounds", True),
    ("the listed grounds guarantee access and do not bar earlier lodging", False),
)

READINGS = {
    "; ".join((count[0], late[0], reply[0], scope[0])): make_reading(
        count[1], late[1], reply[1], scope[1]
    )
    for count, late, reply, scope in product(COUNTS, LATE, REPLY, SCOPE)
}


def case(filed, as_of, responded=None, decision="no_decision", satisfied=False):
    """An approached issuer; as_of and responded are days after filing."""
    return {
        "issuer_approached": True,
        "complaint_date": filed,
        "issuer_responded": responded is not None,
        # A placeholder when there is no response: the input is then meaningless.
        "response_date": filed + timedelta(days=as_of if responded is None else responded),
        "issuer_decision": decision,
        "customer_satisfied": satisfied,
        "as_of_date": filed + timedelta(days=as_of),
    }


def probes():
    found = []

    # The issuer was never approached.
    for as_of in (date(2026, 3, 2), date(2026, 4, 1), date(2026, 6, 1)):
        found.append(
            {
                "issuer_approached": False,
                "complaint_date": date(2026, 3, 2),
                "issuer_responded": False,
                "response_date": date(2026, 3, 2),
                "issuer_decision": "no_decision",
                "customer_satisfied": False,
                "as_of_date": as_of,
            }
        )

    # No response: both sides of the 30 days, over months of different length.
    for filed in (date(2026, 3, 2), date(2026, 2, 10), date(2026, 4, 15), date(2025, 12, 20)):
        for day in (0, 1, 15, 28, 29, 30, 31, 32, 60):
            found.append(case(filed, day))

    filed = date(2026, 3, 2)

    # A response on each side of the 30 days, taken up that day and later.
    for decision, satisfied in product(DECISIONS, (True, False)):
        for responded in (5, 29, 30, 31, 35):
            for as_of in sorted({responded, 29, 30, 31, 45}):
                if as_of >= responded:
                    found.append(case(filed, as_of, responded, decision, satisfied))

    # A decision taken with no response sent.
    for decision in ("accepted", "partly_rejected", "wholly_rejected"):
        for day in (5, 29, 30, 31):
            found.append(case(filed, day, None, decision))

    return found


def valid(x):
    if not x["issuer_approached"]:
        # With no complaint filed there is nothing to respond to or decide.
        return not x["issuer_responded"] and x["issuer_decision"] == "no_decision"
    if x["as_of_date"] < x["complaint_date"]:
        return False
    if x["issuer_responded"]:
        return x["complaint_date"] <= x["response_date"] <= x["as_of_date"]
    return True


VERSIONS: list[Rule] = [
    Rule(
        id="ombudsman-access",
        record="85#2",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 85"
        ),
        effective="2025-11-28",
        inputs=(
            Var("issuer_approached", "bool"),
            Var("complaint_date", "date"),
            Var("issuer_responded", "bool"),
            Var("response_date", "date"),
            Var("issuer_decision", "enum", DECISIONS),
            Var("customer_satisfied", "bool"),
            Var("as_of_date", "date"),
        ),
        outputs=("ombudsman_open",),
        readings=READINGS,
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "Encodes 85#2 and 85#3. Rejection is a ground of its own, so it opens "
            "the route even if the customer is marked satisfied or no response is "
            "recorded. The text does not say in terms that lodging is barred before "
            "a ground arises, so both readings of that are given."
        ),
    )
]
