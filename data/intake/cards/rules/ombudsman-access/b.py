from datetime import date, timedelta
from itertools import product

from rulekit import ANYTHING, Rule, Var, exactly

REJECTED = ("partly_rejected", "wholly_rejected")

# Each point on which the text is open, as {what it is taken to mean: value}.

# Last day of the 30-day period, in days after the filing date.
PERIOD = {
    "30 days counted from the day after filing": 30,
    "30 days counted with the filing day as day 1": 29,
}
# Does a response after the period leave the "does not respond within 30 days"
# condition met?
LATE = {
    "a late response is still a failure to respond in time": True,
    "a late response ends the failure to respond": False,
}
# Is a reply that decides nothing a "response"?
INTERIM = {
    "any reply is a response": True,
    "only a reply deciding the complaint is a response": False,
}
# Does a rejection count before the issuer has responded to the customer?
UNTOLD = {
    "a rejection counts once decided": True,
    "a rejection counts once the customer is told": False,
}
# Are the listed conditions the only way to the Ombudsman, once the issuer has
# been approached?
EXCLUSIVE = {
    "closed until a listed condition is met": True,
    "only going without first approaching the issuer is forbidden": False,
}


def _reading(last_day, late_counts, interim_counts, untold_counts, exclusive):
    def reading(x):
        # "the customer must first approach the concerned card-issuer"
        if not x["issuer_approached"]:
            return {"ombudsman_open": exactly(False)}

        period_end = x["complaint_date"] + timedelta(days=last_day)
        decision = x["issuer_decision"]
        responded = x["issuer_responded"] and (
            interim_counts or decision != "no_decision"
        )

        if responded:
            no_timely_response = late_counts and x["response_date"] > period_end
        else:
            no_timely_response = x["as_of_date"] > period_end
        rejected = decision in REJECTED and (
            untold_counts or x["issuer_responded"]
        )
        dissatisfied = responded and not x["customer_satisfied"]

        if no_timely_response or rejected or dissatisfied:
            return {"ombudsman_open": exactly(True)}
        return {"ombudsman_open": exactly(False) if exclusive else ANYTHING}

    return reading


def _readings():
    points = (PERIOD, LATE, INTERIM, UNTOLD, EXCLUSIVE)
    return {
        "; ".join(names): _reading(
            *(point[name] for point, name in zip(points, names))
        )
        for names in product(*points)
    }


def _valid(x):
    if not x["issuer_approached"]:
        # No complaint with the issuer, so nothing to respond to or decide.
        return not x["issuer_responded"] and x["issuer_decision"] == "no_decision"
    if x["complaint_date"] is None or x["as_of_date"] < x["complaint_date"]:
        return False
    if x["issuer_responded"]:
        return (
            x["response_date"] is not None
            and x["customer_satisfied"] is not None
            and x["complaint_date"] <= x["response_date"] <= x["as_of_date"]
        )
    return True


FILED = date(2026, 3, 2)


def _case(as_of, response=None, decision="no_decision", satisfied=False,
          approached=True):
    """Days are counted from the filing date. With no response, response_date
    and customer_satisfied carry placeholders that no reading looks at; so does
    complaint_date where the issuer was not approached."""
    responded = response is not None
    return {
        "issuer_approached": approached,
        "complaint_date": FILED,
        "issuer_responded": responded,
        "response_date": FILED + timedelta(days=response if responded else 0),
        "issuer_decision": decision,
        "customer_satisfied": satisfied,
        "as_of_date": FILED + timedelta(days=as_of),
    }


def _probes():
    cases = []
    # The issuer was never approached.
    for as_of in (0, 29, 30, 31, 60):
        cases.append(_case(as_of, approached=False))
    # No response, around the end of the 30 days.
    for as_of in (0, 1, 28, 29, 30, 31, 32, 60):
        cases.append(_case(as_of))
    # Decided, but no response given yet.
    for decision in ("accepted", "partly_rejected", "wholly_rejected"):
        for as_of in (10, 29, 30, 31):
            cases.append(_case(as_of, decision=decision))
    # Timely response: every decision, satisfied or not.
    for decision in ("accepted", "no_decision", "partly_rejected",
                     "wholly_rejected"):
        for satisfied in (True, False):
            for as_of in (10, 29, 30, 31, 60):
                cases.append(_case(as_of, 10, decision, satisfied))
    # Response around the end of the 30 days.
    for decision in ("accepted", "no_decision"):
        for satisfied in (True, False):
            for response in (29, 30, 31, 32):
                for as_of in (response, 60):
                    cases.append(_case(as_of, response, decision, satisfied))
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="ombudsman-access",
        record="85#2",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance "
            "and Conduct) Directions, 2025, paragraph 85"
        ),
        effective="2025-11-28",
        inputs=(
            Var("issuer_approached", "bool"),
            Var("complaint_date", "date"),
            Var("issuer_responded", "bool"),
            Var("response_date", "date"),
            Var(
                "issuer_decision",
                "enum",
                ("accepted", "no_decision", "partly_rejected", "wholly_rejected"),
            ),
            Var("customer_satisfied", "bool"),
            Var("as_of_date", "date"),
        ),
        outputs=("ombudsman_open",),
        readings=_readings(),
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "Encodes 85#2 and 85#3. The readings are every combination of five "
            "open points: how the 30 days are counted, whether a late response "
            "cures the failure to respond, whether a reply that decides nothing "
            "is a response, whether a rejection counts before the customer is "
            "told, and whether the listed conditions are exhaustive."
        ),
    )
]
