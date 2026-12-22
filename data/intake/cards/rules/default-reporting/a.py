from rulekit import Allowed, Rule, Var, exactly

from datetime import date, timedelta
from itertools import product


def none_or_from(first):
    """Empty is allowed: the date means nothing if no report was made."""
    return Allowed(lambda d: d is None or d >= first, f"empty or >= {first}")


def make_reading(days_after_intimation, days_after_settlement):
    def reading(x):
        dispute_pending = x["dispute_raised"] and not x["dispute_settled"]
        if (
            not x["procedure_board_approved"]
            or not x["procedure_followed"]
            or not x["cardholder_intimated"]
            or dispute_pending
        ):
            return {"default_reported": exactly(False)}
        # Reporting is allowed, never required; only its day is constrained.
        earliest = []
        if x["intimation_date"] is not None:
            earliest.append(x["intimation_date"] + timedelta(days=days_after_intimation))
        if x["dispute_raised"] and x["dispute_settlement_date"] is not None:
            earliest.append(
                x["dispute_settlement_date"] + timedelta(days=days_after_settlement)
            )
        if not earliest:
            return {}
        return {"report_date": none_or_from(max(earliest))}

    return reading


READINGS = {
    f"{intimation}; {dispute}": make_reading(after_intimation, after_settlement)
    for (intimation, after_intimation), (dispute, after_settlement) in product(
        (
            ("intimation earlier on the day of the report is prior", 0),
            ("intimation must be on an earlier day than the report", 1),
        ),
        (
            ("a report on the day of settlement is after it", 0),
            ("a report must be on a later day than the settlement", 1),
        ),
    )
}


def probes():
    told = date(2026, 4, 10)
    base = {
        "procedure_board_approved": True,
        "procedure_followed": True,
        "cardholder_intimated": True,
        "intimation_date": told,
        "dispute_raised": False,
        "dispute_settled": False,
        "dispute_settlement_date": date(2026, 4, 20),  # not used unless settled
    }
    out = []
    # every combination of the conditions for reporting
    for approved, followed, intimated in product((True, False), repeat=3):
        for raised, settled in ((False, False), (True, False), (True, True)):
            out.append(
                {
                    **base,
                    "procedure_board_approved": approved,
                    "procedure_followed": followed,
                    "cardholder_intimated": intimated,
                    "dispute_raised": raised,
                    "dispute_settled": settled,
                }
            )
    # settlement before, on and after the day of intimation
    for days in (-10, -1, 0, 1, 10):
        out.append(
            {
                **base,
                "dispute_raised": True,
                "dispute_settled": True,
                "dispute_settlement_date": told + timedelta(days=days),
            }
        )
    return out


def valid(x):
    if x["dispute_settled"] and not x["dispute_raised"]:
        return False
    if x["dispute_settled"] and x["dispute_settlement_date"] is None:
        return False
    return not (x["cardholder_intimated"] and x["intimation_date"] is None)


VERSIONS: list[Rule] = [
    Rule(
        id="default-reporting",
        record="36#1",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 36"
        ),
        effective="2025-11-28",
        inputs=(
            Var("procedure_board_approved", "bool"),
            Var("procedure_followed", "bool"),
            Var("cardholder_intimated", "bool"),
            Var("intimation_date", "date"),
            Var("dispute_raised", "bool"),
            Var("dispute_settled", "bool"),
            Var("dispute_settlement_date", "date"),
        ),
        outputs=("default_reported", "report_date"),
        readings=READINGS,
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "Encodes 36#1 and 36#4 together. The text sets no least number of "
            "days between the intimation and the report."
        ),
    )
]
