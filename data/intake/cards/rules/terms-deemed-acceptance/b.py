from rulekit import ANYTHING, Rule, Var, exactly

from datetime import date, timedelta


def _reading(notice_day_counts, deeming_is_automatic):
    def reading(x):
        if not x["notice_given"]:
            return {"deemed_accepted": exactly(False)}
        last = x["notice_date"] + timedelta(days=29 if notice_day_counts else 30)
        if x["as_of_date"] <= last:
            return {"deemed_accepted": exactly(False)}
        if x["withdrawn"] and x["withdrawal_date"] <= last:
            return {"deemed_accepted": exactly(False)}
        return {"deemed_accepted": exactly(True) if deeming_is_automatic else ANYTHING}

    return reading


def _probes():
    notice = date(2026, 3, 10)

    def case(as_of, withdrawal=None, given=True, day=notice):
        """Days are counted from the notice."""
        return {
            "notice_given": given,
            "notice_date": day,
            "withdrawn": withdrawal is not None,
            "withdrawal_date": day + timedelta(days=withdrawal or 0),
            "as_of_date": day + timedelta(days=as_of),
        }

    # the end of the notice period, with no withdrawal
    cases = [case(as_of) for as_of in (0, 1, 28, 29, 30, 31, 32, 90)]
    # a withdrawal inside the period, at its end, and after it
    for withdrawal in (0, 1, 28, 29, 30, 31, 40):
        cases.append(case(60, withdrawal))
    cases.append(case(10, 5))
    cases.append(case(30, 30))
    cases.append(case(31, 31))
    # no notice
    cases.append(case(31, given=False))
    cases.append(case(90, given=False))
    cases.append(case(60, 5, given=False))
    # the period runs over February, in a common and a leap year
    for day in (date(2026, 2, 10), date(2028, 2, 10)):
        for as_of in (29, 30, 31):
            cases.append(case(as_of, day=day))
    return cases


def _valid(x):
    if x["notice_given"] and x["notice_date"] is None:
        return False
    if x["withdrawn"]:
        if x["withdrawal_date"] is None:
            return False
        # The withdrawal answers the notice, so it cannot come before it.
        if x["notice_given"] and x["withdrawal_date"] < x["notice_date"]:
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
            "thirty days counted from the day after the notice; "
            "the card-issuer need not rely on the deemed acceptance": _reading(False, False),
            "thirty days counted from the day after the notice; "
            "acceptance follows automatically": _reading(False, True),
            "day of the notice is the first of the thirty days; "
            "the card-issuer need not rely on the deemed acceptance": _reading(True, False),
            "day of the notice is the first of the thirty days; "
            "acceptance follows automatically": _reading(True, True),
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "Acceptance is deemed only after the period, so not on its last day. A "
            "withdrawal after the period does not undo it."
        ),
    )
]
