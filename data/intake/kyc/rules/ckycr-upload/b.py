from rulekit import Allowed, Rule, Var, at_most

from datetime import date, timedelta
from typing import Any

# 65(5) and 65(6): accounts opened on or after these dates are "new" accounts,
# uploaded under 65(2). Accounts opened before them fall under 65(8).
SCB_INDIVIDUAL_FROM = date(2017, 1, 1)
OTHER_INDIVIDUAL_FROM = date(2017, 4, 1)
LEGAL_ENTITY_FROM = date(2021, 4, 1)

# 65(5): SCBs had until this day for accounts opened during January 2017.
JANUARY_2017_END = date(2017, 1, 31)
JANUARY_2017_DEADLINE = date(2017, 2, 1)


def _new_from(x: dict[str, Any]) -> date:
    if x["customer_type"] == "legal_entity":
        return LEGAL_ENTITY_FROM
    if x["is_scheduled_commercial_bank"]:
        return SCB_INDIVIDUAL_FROM
    return OTHER_INDIVIDUAL_FROM


def _reading(days_after_start: int = 10, later_account_restarts: bool = False,
             days_after_updation: int = 0):
    def reading(x: dict[str, Any]) -> dict[str, Allowed]:
        opened = x["opening_date"]
        new_from = _new_from(x)

        if opened < new_from:
            # 65(8): due at the earlier of periodic updation and receipt of
            # updated information. An event before uploading began for this
            # kind of account set no deadline.
            events = [
                day
                for day in (x.get("periodic_updation_date"),
                            x.get("updated_info_received_date"))
                if day is not None and day >= new_from
            ]
            if not events:
                return {}
            due = min(events) + timedelta(days=days_after_updation)
            return {"upload_date": at_most(due)}

        # 65(2)
        due = x["relationship_start_date"] + timedelta(days=days_after_start)
        if later_account_restarts and opened > due:
            due = opened + timedelta(days=days_after_start)
        if (x["customer_type"] == "individual"
                and x["is_scheduled_commercial_bank"]
                and opened <= JANUARY_2017_END):
            due = max(due, JANUARY_2017_DEADLINE)
        return {"upload_date": at_most(due)}

    return reading


def _valid(x: dict[str, Any]) -> bool:
    start = x["relationship_start_date"]
    if start > x["opening_date"]:
        return False  # opening an account is itself an account-based relationship
    return all(
        day is None or day >= start
        for day in (x.get("periodic_updation_date"),
                    x.get("updated_info_received_date"))
    )


# A day after every opening date probed, for an event the case does not turn on.
LATE = date(2026, 2, 16)


def _case(customer: str, scb: bool, opened: date, start: date | None = None,
          periodic: date = LATE, received: date = LATE) -> dict[str, Any]:
    return {
        "customer_type": customer,
        "is_scheduled_commercial_bank": scb,
        "relationship_start_date": opened if start is None else start,
        "opening_date": opened,
        "periodic_updation_date": periodic,
        "updated_info_received_date": received,
    }


def _probes() -> list[dict[str, Any]]:
    early, late = date(2025, 12, 10), LATE
    events = [
        (late, late),
        (late, early),
        (early, late),
        (early, early),
    ]
    cases = []

    # Both sides of each opening-date threshold, with every pattern of events.
    for customer in ("individual", "legal_entity"):
        for scb in (True, False):
            for new_from in (SCB_INDIVIDUAL_FROM, OTHER_INDIVIDUAL_FROM,
                             LEGAL_ENTITY_FROM):
                for opened in (new_from - timedelta(days=1), new_from):
                    for periodic, received in events:
                        cases.append(_case(customer, scb, opened,
                                           periodic=periodic, received=received))

    # The February 1, 2017 allowance, around where 10 days overtakes it.
    for scb in (True, False):
        for opened in (date(2017, 1, 21), date(2017, 1, 22), date(2017, 1, 23),
                       date(2017, 1, 24), date(2017, 1, 31), date(2017, 2, 1)):
            cases.append(_case("individual", scb, opened))

    # Accounts opened under these Directions, on the day the relationship
    # commenced and after it, around the end of the 10 days.
    start = date(2025, 11, 28)
    for customer in ("individual", "legal_entity"):
        for scb in (True, False):
            for gap in (0, 1, 5, 9, 10, 11, 60):
                cases.append(_case(customer, scb, start + timedelta(days=gap),
                                   start=start))

    # A new account for a customer whose relationship is older than uploading.
    cases.append(_case("individual", True, date(2025, 12, 1),
                       start=date(2010, 6, 1)))
    cases.append(_case("legal_entity", True, date(2025, 12, 1),
                       start=date(2019, 6, 3)))

    # Events on both sides of the day uploading began for the account.
    for customer, scb, new_from in (
        ("individual", True, SCB_INDIVIDUAL_FROM),
        ("individual", False, OTHER_INDIVIDUAL_FROM),
        ("legal_entity", True, LEGAL_ENTITY_FROM),
    ):
        opened = date(2014, 5, 5)
        for event in (new_from - timedelta(days=1), new_from):
            cases.append(_case(customer, scb, opened, periodic=event))
            cases.append(_case(customer, scb, opened, periodic=late,
                               received=event))
            cases.append(_case(customer, scb, opened, periodic=event,
                               received=event))
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="ckycr-upload",
        record="65#2",
        cite="RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
             "paragraph 65(2) and paragraph 65(8), first sentence, "
             "with paragraph 65(5) and (6)",
        effective="2025-11-28",
        inputs=(
            Var("customer_type", "enum", ("individual", "legal_entity")),
            Var("is_scheduled_commercial_bank", "bool"),
            Var("relationship_start_date", "date"),
            Var("opening_date", "date"),
            Var("periodic_updation_date", "date"),
            Var("updated_info_received_date", "date"),
        ),
        outputs=("upload_date",),
        readings={
            "10 days start the day after commencement; older accounts are due "
            "on the day of updation or receipt": _reading(),
            "the day of commencement is the first of the 10 days":
                _reading(days_after_start=9),
            "an account opened after the 10 days have run begins its own "
            "10 days": _reading(later_account_restarts=True),
            "'at the time of' updation or receipt allows the seven days "
            "65(8) gives for furnishing updated information":
                _reading(days_after_updation=7),
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes="'Or earlier, when' is read as whichever event comes first, not "
              "as an option for the bank to wait for periodic updation. "
              "Uploading before the deadline is always allowed.",
    )
]
