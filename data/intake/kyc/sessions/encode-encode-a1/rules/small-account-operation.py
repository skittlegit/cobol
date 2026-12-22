from rulekit import Rule, Var, exactly

from datetime import date, timedelta
from itertools import product

ONE_DAY = timedelta(days=1)
RELAXED_FROM = date(2020, 4, 1)
RELAXED_TO = date(2020, 6, 30)


def _anniversary(day, years):
    """The same date some years later; 1 March where 29 February has none."""
    try:
        return day.replace(year=day.year + years)
    except ValueError:
        return date(day.year + years, 3, 1)


# The last day of a period of 12 months times `years` from a day. An account opened
# on 29 February ends its period on 28 February or 1 March: one under each reading.
LAST_DAY = {
    "the first day counts in the 12 months": (
        lambda day, years: _anniversary(day, years) - ONE_DAY
    ),
    "the first day does not count in the 12 months": _anniversary,
}


# Whether a prisoner's proof of address has been submitted 'annually'.
def _within_12_months_from_opening(opening, as_of, proof, last_day):
    start = opening if proof is None else max(opening, proof)
    return as_of <= last_day(start, 1)


def _within_12_months_from_the_outset(opening, as_of, proof, last_day):
    return proof is not None and as_of <= last_day(proof, 1)


def _once_in_each_account_year(opening, as_of, proof, last_day):
    completed = as_of.year - opening.year
    if _anniversary(opening, completed) > as_of:
        completed -= 1
    if completed <= 0:
        return True  # the first year is still running
    return proof is not None and proof >= _anniversary(opening, completed - 1)


ANNUAL_PROOF = {
    "jail proof is due within 12 months of opening, then of the last proof": (
        _within_12_months_from_opening
    ),
    "jail proof no older than 12 months is needed from the outset": (
        _within_12_months_from_the_outset
    ),
    "jail proof is due once in each year of the account": _once_in_each_account_year,
}
APPLIES = {
    "'applies' means applies for the extension": True,
    "'applies' means applies for an OVD": False,
}
IN_FIRST_12_MONTHS = {
    "the OVD must be applied for in the first 12 months, evidence may follow": False,
    "the evidence must be furnished in the first 12 months": True,
}
PRISONER_IN_NOTIFIED_PERIOD = {
    "the jail proof condition holds in a notified period": True,
    "a notified period overrides the jail proof condition": False,
}


def _extension_conditions_met(x, first_period_end, request_needed, evidence_in_time):
    applied, evidence = x["ovd_application_date"], x["ovd_evidence_date"]
    if request_needed and not x["extension_applied"]:
        return False
    if applied is None or evidence is None or evidence > x["as_of_date"]:
        return False
    if evidence_in_time:
        return evidence <= first_period_end
    return x["opening_date"] <= applied <= first_period_end


def _reading(last_day, proof_is_annual, request_needed, evidence_in_time, proof_always):
    def operational(x):
        opening, as_of = x["opening_date"], x["as_of_date"]
        proof_ok = not x["holder_is_prisoner"] or proof_is_annual(
            opening, as_of, x["jail_address_proof_date"], last_day
        )
        if x["in_notified_period"] or RELAXED_FROM <= as_of <= RELAXED_TO:
            return proof_ok or not proof_always
        if not proof_ok:
            return False
        first_period_end = last_day(opening, 1)
        if as_of <= first_period_end:
            return True
        if as_of > last_day(opening, 2):
            return False
        return x["extension_granted"] and _extension_conditions_met(
            x, first_period_end, request_needed, evidence_in_time
        )

    def reading(x):
        if not x["is_small_account"]:
            return {}
        return {"account_operational": exactly(bool(operational(x)))}

    return reading


def _valid(x):
    applied, evidence = x["ovd_application_date"], x["ovd_evidence_date"]
    proof = x["jail_address_proof_date"]
    if x["as_of_date"] < x["opening_date"]:
        return False
    if evidence is not None and (applied is None or evidence < applied):
        return False
    return proof is None or proof <= x["as_of_date"]


def _case(as_of, **changes):
    case = {
        "is_small_account": True,
        "opening_date": date(2026, 1, 15),
        "as_of_date": as_of,
        "extension_applied": False,
        "extension_granted": False,
        "ovd_application_date": None,
        "ovd_evidence_date": None,
        "in_notified_period": False,
        "holder_is_prisoner": False,
        "jail_address_proof_date": None,
    }
    case.update(changes)
    return case


def probes():
    extended = {
        "extension_applied": True,
        "extension_granted": True,
        "ovd_application_date": date(2026, 10, 1),
        "ovd_evidence_date": date(2026, 11, 1),
    }
    first_end = (date(2027, 1, 14), date(2027, 1, 15), date(2027, 1, 16))
    second_end = (date(2028, 1, 14), date(2028, 1, 15), date(2028, 1, 16))
    later = date(2027, 6, 1)

    cases = [_case(date(2026, 1, 15)), _case(date(2026, 6, 1))]
    for as_of in first_end + second_end:
        cases.append(_case(as_of))
        cases.append(_case(as_of, **extended))
        cases.append(_case(as_of, in_notified_period=True))
        cases.append(_case(as_of, is_small_account=False))

    # Each condition of the extension missing in turn.
    for missing in (
        {"extension_applied": False},
        {"extension_granted": False},
        {"ovd_evidence_date": None},
        {"ovd_application_date": None, "ovd_evidence_date": None},
    ):
        cases.append(_case(later, **{**extended, **missing}))

    # The application, then the evidence, around the end of the first 12 months.
    for day in first_end:
        cases.append(
            _case(
                later,
                **{**extended, "ovd_application_date": day, "ovd_evidence_date": day},
            )
        )
        cases.append(_case(later, **{**extended, "ovd_evidence_date": day}))
    # Applied for before the account was opened; evidence only after the as-of date.
    cases.append(
        _case(later, **{**extended, "ovd_application_date": date(2026, 1, 14)})
    )
    cases.append(_case(later, **{**extended, "ovd_evidence_date": date(2027, 6, 2)}))

    # An account opened on 29 February.
    for as_of in (
        date(2029, 2, 27),
        date(2029, 2, 28),
        date(2029, 3, 1),
        date(2029, 3, 2),
    ):
        cases.append(_case(as_of, opening_date=date(2028, 2, 29)))

    # The period the paragraph itself names.
    for as_of in (
        date(2020, 3, 31),
        date(2020, 4, 1),
        date(2020, 6, 30),
        date(2020, 7, 1),
    ):
        cases.append(_case(as_of, opening_date=date(2018, 1, 15)))

    # Prisoners: proof never given, recent, and around 12 months old.
    for notified in (False, True):
        prisoner = {"holder_is_prisoner": True, "in_notified_period": notified}
        cases.append(_case(date(2026, 6, 1), **prisoner))
        cases.append(
            _case(
                date(2026, 6, 1),
                jail_address_proof_date=date(2026, 1, 15),
                **prisoner,
            )
        )
        for as_of in first_end:
            cases.append(_case(as_of, **{**extended, **prisoner}))
        for as_of in (
            date(2027, 5, 31),
            date(2027, 6, 1),
            date(2027, 6, 2),
            date(2028, 1, 14),
        ):
            cases.append(
                _case(
                    as_of,
                    **{
                        **extended,
                        **prisoner,
                        "jail_address_proof_date": date(2026, 6, 1),
                    },
                )
            )
    return cases


READINGS = {
    "; ".join(names): _reading(
        LAST_DAY[names[0]],
        ANNUAL_PROOF[names[1]],
        APPLIES[names[2]],
        IN_FIRST_12_MONTHS[names[3]],
        PRISONER_IN_NOTIFIED_PERIOD[names[4]],
    )
    for names in product(
        LAST_DAY,
        ANNUAL_PROOF,
        APPLIES,
        IN_FIRST_12_MONTHS,
        PRISONER_IN_NOTIFIED_PERIOD,
    )
}


VERSIONS: list[Rule] = [
    Rule(
        id="small-account-operation",
        record="28#10",
        cite="RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
        "paragraph 28(4)(v), with (ii) and (vii)",
        effective="2025-11-28",
        inputs=(
            Var("is_small_account", "bool"),
            Var("opening_date", "date"),
            Var("as_of_date", "date"),
            Var("extension_applied", "bool"),
            Var("extension_granted", "bool"),
            Var("ovd_application_date", "date"),
            Var("ovd_evidence_date", "date"),
            Var("in_notified_period", "bool"),
            Var("holder_is_prisoner", "bool"),
            Var("jail_address_proof_date", "date"),
        ),
        outputs=("account_operational",),
        readings=READINGS,
        probes=probes,
        valid=_valid,
        source="primary",
        notes="The account 'shall remain operational' in its first 12 months, in a "
        "granted extension whose conditions are met, and in a notified period; "
        "otherwise its period of operation has ended.",
    )
]
