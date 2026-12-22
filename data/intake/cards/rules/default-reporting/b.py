from rulekit import Allowed, Rule, Var, exactly

from datetime import date, timedelta


def _none_or_from(first):
    return Allowed(
        lambda value: value is None or value >= first,
        f"empty, or on or after {first}",
    )


def _reading(intimation_same_day, settlement_same_day):
    def reading(x):
        may_report = (
            x["procedure_board_approved"]
            and x["procedure_followed"]
            and x["cardholder_intimated"]
            and (not x["dispute_raised"] or x["dispute_settled"])
        )
        if not may_report:
            return {"default_reported": exactly(False)}
        # Reporting is allowed, never required; only its day is constrained.
        starts = []
        if x["intimation_date"] is not None:
            gap = timedelta(days=0 if intimation_same_day else 1)
            starts.append(x["intimation_date"] + gap)
        if x["dispute_raised"] and x["dispute_settlement_date"] is not None:
            gap = timedelta(days=0 if settlement_same_day else 1)
            starts.append(x["dispute_settlement_date"] + gap)
        if not starts:
            return {}
        return {"report_date": _none_or_from(max(starts))}

    return reading


def _probes():
    day = date(2026, 3, 10)

    def case(
        approved=True,
        followed=True,
        intimated=True,
        raised=False,
        settled=False,
        settlement=day,
    ):
        return {
            "procedure_board_approved": approved,
            "procedure_followed": followed,
            "cardholder_intimated": intimated,
            "intimation_date": day,
            "dispute_raised": raised,
            "dispute_settled": settled,
            "dispute_settlement_date": settlement,
        }

    cases = [
        case(),
        case(approved=False),
        case(followed=False),
        case(approved=False, followed=False),
        case(intimated=False),
        case(raised=True),
        case(intimated=False, raised=True),
        case(intimated=False, raised=True, settled=True, settlement=day),
        case(approved=False, raised=True, settled=True, settlement=day),
        case(followed=False, raised=True, settled=True, settlement=day),
    ]
    # the settlement before, on and after the day of the intimation
    for days in (-30, -1, 0, 1, 30):
        cases.append(
            case(raised=True, settled=True, settlement=day + timedelta(days=days))
        )
    return cases


def _valid(x):
    if x["cardholder_intimated"] and x["intimation_date"] is None:
        return False
    if x["dispute_settled"]:
        return x["dispute_raised"] and x["dispute_settlement_date"] is not None
    return True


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
        readings={
            "intimation earlier on the day of reporting is prior; "
            "reporting on the day of settlement is after it": _reading(True, True),
            "intimation earlier on the day of reporting is prior; "
            "reporting must wait until the day after settlement": _reading(True, False),
            "intimation must be on an earlier day than reporting; "
            "reporting on the day of settlement is after it": _reading(False, True),
            "intimation must be on an earlier day than reporting; "
            "reporting must wait until the day after settlement": _reading(False, False),
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes="Encodes 36#1 and 36#4 together. Not reporting is always allowed.",
    )
]
