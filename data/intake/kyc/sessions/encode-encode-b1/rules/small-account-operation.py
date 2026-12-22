from rulekit import Rule, Var, exactly

from datetime import date, timedelta


def anniversary(start, years, to_march):
    """The same day `years` on; 29 February goes to 1 March or 28 February."""
    try:
        return start.replace(year=start.year + years)
    except ValueError:
        if to_march:
            return date(start.year + years, 3, 1)
        return date(start.year + years, 2, 28)


# The last day of a period of 12-month years that starts on a given day.
LAST_DAY = {
    "months_end_on_anniversary": lambda start, years: anniversary(start, years, False),
    "months_end_on_anniversary_29_feb_to_1_mar": (
        lambda start, years: anniversary(start, years, True)
    ),
    "months_end_day_before_anniversary": (
        lambda start, years: anniversary(start, years, True) - timedelta(days=1)
    ),
}


# What the proviso's "during the first 12 months" is about.
def ovd_applied_for_in_first_12_months(x, last_day):
    applied, evidence = x["ovd_application_date"], x["ovd_evidence_date"]
    if applied is None or evidence is None:
        return False
    return x["opening_date"] <= applied <= last_day(x["opening_date"], 1)


def evidence_furnished_in_first_12_months(x, last_day):
    applied, evidence = x["ovd_application_date"], x["ovd_evidence_date"]
    if applied is None or evidence is None:
        return False
    return evidence <= last_day(x["opening_date"], 1)


TIMING = {
    "ovd_applied_for_in_first_12_months": ovd_applied_for_in_first_12_months,
    "evidence_furnished_in_first_12_months": evidence_furnished_in_first_12_months,
}

# What the holder "applies" for.
APPLIES = {
    "holder_applies_for_extension": True,
    "holder_applies_for_ovd_only": False,
}


# When a prisoner "annually submits" the proof of address.
def proof_within_last_12_months(x, last_day):
    proof = x["jail_address_proof_date"]
    return proof is not None and x["as_of_date"] <= last_day(proof, 1)


def proof_within_last_12_months_after_first_year(x, last_day):
    if x["as_of_date"] <= last_day(x["opening_date"], 1):
        return True
    return proof_within_last_12_months(x, last_day)


def proof_once_in_each_completed_account_year(x, last_day):
    opening, as_of = x["opening_date"], x["as_of_date"]
    completed = 0
    while as_of > last_day(opening, completed + 1):
        completed += 1
    if completed == 0:
        return True
    if completed == 1:
        year_start = opening
    else:
        year_start = last_day(opening, completed - 1) + timedelta(days=1)
    proof = x["jail_address_proof_date"]
    return proof is not None and proof >= year_start


ANNUAL = {
    "jail_proof_in_last_12_months": proof_within_last_12_months,
    "jail_proof_in_last_12_months_after_first_year": (
        proof_within_last_12_months_after_first_year
    ),
    "jail_proof_once_each_account_year": proof_once_in_each_completed_account_year,
}


def make_reading(last_day, in_time, needs_extension_application, jail_proof_ok):
    def read(x):
        if not x["is_small_account"]:
            return {}
        opening, as_of = x["opening_date"], x["as_of_date"]
        notified = (
            x["in_notified_period"]
            or date(2020, 4, 1) <= as_of <= date(2020, 6, 30)
        )
        if x["holder_is_prisoner"] and not jail_proof_ok(x, last_day):
            # 28(4)(vii) overrides (v) and (vi), not (ii), yet says flatly that
            # the account shall remain operational: left open where they meet.
            return {} if notified else {"account_operational": exactly(False)}
        if notified or as_of <= last_day(opening, 1):
            return {"account_operational": exactly(True)}
        extended = (
            x["extension_granted"]
            and (x["extension_applied"] or not needs_extension_application)
            and in_time(x, last_day)
        )
        return {
            "account_operational": exactly(
                bool(extended and as_of <= last_day(opening, 2))
            )
        }

    return read


READINGS = {
    f"{count}__{timing}__{applies}__{annual}": make_reading(
        last_day, in_time, needs_application, jail_proof_ok
    )
    for count, last_day in LAST_DAY.items()
    for timing, in_time in TIMING.items()
    for applies, needs_application in APPLIES.items()
    for annual, jail_proof_ok in ANNUAL.items()
}


def valid(x):
    as_of = x["as_of_date"]
    applied, evidence = x["ovd_application_date"], x["ovd_evidence_date"]
    if x["opening_date"] > as_of:
        return False
    # What was done by the as-of date cannot be dated after it.
    for day in (applied, evidence, x["jail_address_proof_date"]):
        if day is not None and day > as_of:
            return False
    # Evidence of an application needs an earlier or same-day application.
    if evidence is not None and (applied is None or applied > evidence):
        return False
    return True


def case(as_of, **changes):
    x = {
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
    x.update(changes)
    return x


def extended(as_of, applied=date(2026, 6, 1), evidence=date(2026, 6, 10), **changes):
    settings = {
        "extension_applied": True,
        "extension_granted": True,
        "ovd_application_date": applied,
        "ovd_evidence_date": evidence,
    }
    settings.update(changes)
    return case(as_of, **settings)


def probes():
    first_end = (
        date(2027, 1, 13),
        date(2027, 1, 14),
        date(2027, 1, 15),
        date(2027, 1, 16),
    )
    second_end = (
        date(2028, 1, 13),
        date(2028, 1, 14),
        date(2028, 1, 15),
        date(2028, 1, 16),
    )
    second_year = date(2027, 6, 1)
    cases = [case(date(2026, 1, 15)), case(date(2026, 7, 1))]
    cases += [case(day) for day in first_end]
    cases += [extended(day) for day in first_end + second_end]
    # The conditions for the extension, one missing at a time.
    cases += [
        extended(second_year),
        extended(second_year, extension_granted=False),
        extended(second_year, extension_applied=False),
        extended(second_year, evidence=None),
        extended(second_year, applied=None, evidence=None),
        extended(second_year, applied=date(2025, 12, 20)),
        extended(second_year, evidence=date(2027, 2, 1)),
    ]
    # The OVD application and the evidence around the end of the 12 months.
    cases += [extended(second_year, applied=day, evidence=day) for day in first_end]
    cases += [extended(second_year, evidence=day) for day in first_end]
    # Periods the Central Government notifies.
    cases += [
        case(second_year, in_notified_period=True),
        case(date(2028, 6, 1), in_notified_period=True),
        extended(date(2028, 6, 1), in_notified_period=True),
        extended(date(2028, 6, 1)),
    ]
    # Prisoners.
    cases += [
        case(date(2026, 7, 1), holder_is_prisoner=True),
        case(
            date(2026, 7, 1),
            holder_is_prisoner=True,
            jail_address_proof_date=date(2026, 1, 15),
        ),
        extended(second_year, holder_is_prisoner=True),
        extended(
            second_year,
            holder_is_prisoner=True,
            jail_address_proof_date=date(2025, 12, 1),
        ),
        case(second_year, holder_is_prisoner=True, in_notified_period=True),
    ]
    for proof in (
        date(2026, 5, 31),
        date(2026, 6, 1),
        date(2026, 6, 2),
        date(2027, 3, 1),
    ):
        cases.append(
            extended(
                second_year,
                holder_is_prisoner=True,
                jail_address_proof_date=proof,
            )
        )
    # Opened on 29 February.
    cases += [
        case(day, opening_date=date(2028, 2, 29))
        for day in (
            date(2029, 2, 27),
            date(2029, 2, 28),
            date(2029, 3, 1),
            date(2029, 3, 2),
        )
    ]
    # Not a small account.
    cases.append(case(second_year, is_small_account=False))
    return cases


VERSIONS: list[Rule] = [
    Rule(
        id="small-account-operation",
        record="28#10",
        cite=(
            "RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
            "paragraph 28(4)(v), with 28(4)(ii) and (vii)"
        ),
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
        valid=valid,
        source="primary",
        notes=(
            "'Shall remain operational' is taken to bind both ways: the account "
            "runs for the period and stops after it. The bank 'can' extend, so "
            "without its extension the account stops after 12 months."
        ),
    )
]
