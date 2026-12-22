from rulekit import Allowed, Rule, Var, exactly

from datetime import date, timedelta


def _none_or_by(last):
    return Allowed(
        lambda value: value is None or value <= last,
        f"empty, or on or before {last}",
    )


def _reading(settlement_day_counts, same_day_is_after):
    def reading(x):
        if not (x["reported_as_defaulter"] and x["dues_settled"]):
            return {}
        reported, settled = x["report_date"], x["settlement_date"]
        if settled < reported or (settled == reported and not same_day_is_after):
            return {}
        last = settled + timedelta(days=29 if settlement_day_counts else 30)
        required = {"status_update_date": _none_or_by(last)}
        if x["as_of_date"] > last:
            required["status_updated"] = exactly(True)
        return required

    return reading


def _probes():
    settled = date(2026, 3, 10)

    def case(reported=-40, as_of=31, settlement=settled):
        """Days are counted from the settlement; None means not reported."""
        return {
            "reported_as_defaulter": reported is not None,
            "report_date": settlement
            + timedelta(days=-40 if reported is None else reported),
            "dues_settled": True,
            "settlement_date": settlement,
            "as_of_date": settlement + timedelta(days=as_of),
        }

    cases = [case(as_of=days) for days in (0, 1, 28, 29, 30, 31, 32, 90)]
    # the settlement one day after, on, and one day before the report
    for reported in (-1, 0, 1):
        for as_of in (29, 30, 31):
            cases.append(case(reported=reported, as_of=as_of))
    # the thirty days run over February, in a common and a leap year
    for settlement in (date(2026, 2, 10), date(2028, 2, 10)):
        for as_of in (29, 30, 31):
            cases.append(case(as_of=as_of, settlement=settlement))
    cases.append(case(reported=None))
    unsettled = {
        "reported_as_defaulter": True,
        "report_date": date(2026, 1, 29),
        "dues_settled": False,
        "settlement_date": settled,
        "as_of_date": date(2026, 4, 10),
    }
    cases.append(unsettled)
    cases.append({**unsettled, "reported_as_defaulter": False})
    return cases


def _valid(x):
    if x["reported_as_defaulter"]:
        if x["report_date"] is None or x["report_date"] > x["as_of_date"]:
            return False
    if x["dues_settled"]:
        if x["settlement_date"] is None or x["settlement_date"] > x["as_of_date"]:
            return False
    return True


VERSIONS: list[Rule] = [
    Rule(
        id="default-status-update",
        record="36#2",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 36"
        ),
        effective="2025-11-28",
        inputs=(
            Var("reported_as_defaulter", "bool"),
            Var("report_date", "date"),
            Var("dues_settled", "bool"),
            Var("settlement_date", "date"),
            Var("as_of_date", "date"),
        ),
        outputs=("status_updated", "status_update_date"),
        readings={
            "thirty days counted from the day after settlement; "
            "settlement on the day of the report is after it": _reading(False, True),
            "thirty days counted from the day after settlement; "
            "settlement must be on a later day than the report": _reading(False, False),
            "day of settlement is the first of the thirty days; "
            "settlement on the day of the report is after it": _reading(True, True),
            "day of settlement is the first of the thirty days; "
            "settlement must be on a later day than the report": _reading(True, False),
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "The update may still be made on the last day, so it is required to "
            "exist only when the day of looking is later than that."
        ),
    )
]
