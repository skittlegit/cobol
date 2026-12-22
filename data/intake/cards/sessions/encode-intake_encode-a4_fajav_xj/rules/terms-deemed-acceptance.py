from rulekit import Rule, Var, exactly

from datetime import date, timedelta


def make_reading(last_day_offset):
    def reading(x):
        not_accepted = {"deemed_accepted": exactly(False)}
        if not x["notice_given"]:
            return not_accepted  # no notice period has run
        last = x["notice_date"] + timedelta(days=last_day_offset)
        if x["as_of_date"] <= last:
            return not_accepted  # the period is still running
        if x["withdrawn"] and x["notice_date"] <= x["withdrawal_date"] <= last:
            return not_accepted
        return {}  # may be deemed to accept; not holding them to it is kinder

    return reading


def probes():
    told = date(2026, 6, 10)

    def day(n):
        return told + timedelta(days=n)

    base = {
        "notice_given": True,
        "notice_date": told,
        "withdrawn": False,
        "withdrawal_date": day(5),  # not used unless withdrawn
        "as_of_date": day(31),
    }
    out = []
    for n in (0, 1, 28, 29, 30, 31, 32, 60):
        out.append({**base, "as_of_date": day(n)})
    # withdrawal in the period, on its last day and after it
    for withdrew in (0, 1, 28, 29, 30, 31, 40):
        for seen in (withdrew, 31, 45):
            if seen >= withdrew:
                out.append(
                    {
                        **base,
                        "withdrawn": True,
                        "withdrawal_date": day(withdrew),
                        "as_of_date": day(seen),
                    }
                )
    for withdrawn in (True, False):
        out.append(
            {
                **base,
                "notice_given": False,  # so notice_date is not used
                "withdrawn": withdrawn,
            }
        )
    # periods across February, where 30 days is not a month
    for start in (date(2027, 1, 31), date(2028, 1, 31)):
        for n in (29, 30, 31):
            out.append(
                {
                    **base,
                    "notice_date": start,
                    "as_of_date": start + timedelta(days=n),
                }
            )
    return out


def valid(x):
    if x["notice_given"]:
        if x["notice_date"] is None or x["notice_date"] > x["as_of_date"]:
            return False
    if x["withdrawn"]:
        if x["withdrawal_date"] is None or x["withdrawal_date"] > x["as_of_date"]:
            return False
    return True


VERSIONS: list[Rule] = [
    Rule(
        id="terms-deemed-acceptance",
        record="79#2",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 79"
        ),
        effective="2025-11-28",
        inputs=(
            Var("notice_given", "bool"),
            Var("notice_date", "date"),
            Var("withdrawn", "bool"),
            Var("withdrawal_date", "date"),
            Var("as_of_date", "date"),
        ),
        outputs=("deemed_accepted",),
        readings={
            "30 days counted from the day after the notice": make_reading(30),
            "30 days counted with the notice day as the first": make_reading(29),
        },
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "Acceptance is deemed only 'after' the period, so never on its last "
            "day. The text does not say what a withdrawal after the period does."
        ),
    )
]
