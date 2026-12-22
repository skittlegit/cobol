from rulekit import Allowed, Rule, Var, exactly

from datetime import date, timedelta
from itertools import product


def none_or_until(last):
    """Empty is allowed here: status_updated judges a missing update."""
    return Allowed(lambda d: d is None or d <= last, f"empty or <= {last}")


def make_reading(days_after, same_day_is_after):
    def reading(x):
        if not x["reported_as_defaulter"] or not x["dues_settled"]:
            return {}
        reported, settled = x["report_date"], x["settlement_date"]
        if settled < reported or (settled == reported and not same_day_is_after):
            return {}  # not settled "after having been reported"
        last = settled + timedelta(days=days_after)
        required = {"status_update_date": none_or_until(last)}
        if x["as_of_date"] > last:
            required["status_updated"] = exactly(True)
        return required

    return reading


READINGS = {
    f"{count}; {same_day}": make_reading(days, counts)
    for (count, days), (same_day, counts) in product(
        (
            ("30 days counted from the day after settlement", 30),
            ("30 days counted with the settlement day as the first", 29),
        ),
        (
            ("settlement on the day of the report is after it", True),
            ("settlement must be on a later day than the report", False),
        ),
    )
}


def probes():
    settled = date(2026, 5, 10)
    base = {
        "reported_as_defaulter": True,
        "report_date": date(2026, 3, 1),
        "dues_settled": True,
        "settlement_date": settled,
        "as_of_date": settled + timedelta(days=31),
    }
    out = []
    for days in (0, 1, 28, 29, 30, 31, 32, 90):
        out.append({**base, "as_of_date": settled + timedelta(days=days)})
    # settlement before, on and after the day of the report
    for days in (-1, 0, 1):
        out.append({**base, "report_date": settled - timedelta(days=days)})
    # not reported, or not settled: the date that goes with it is not used
    out.append({**base, "reported_as_defaulter": False})
    out.append({**base, "dues_settled": False})
    out.append({**base, "reported_as_defaulter": False, "dues_settled": False})
    # periods across February, where 30 days is not a month
    for start in (date(2027, 1, 31), date(2028, 1, 31)):
        for days in (29, 30, 31):
            out.append(
                {
                    **base,
                    "settlement_date": start,
                    "as_of_date": start + timedelta(days=days),
                }
            )
    return out


def valid(x):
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
        readings=READINGS,
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "On the last day itself the issuer still has time, so a missing "
            "update is a breach only from the day after."
        ),
    )
]
