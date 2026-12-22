from rulekit import Allowed, Rule, Var, at_most

from datetime import date, timedelta

# Paragraph 65(5) and (6): accounts opened on or after these dates are uploaded
# as new accounts; accounts opened before them fall under paragraph 65(8).
SCB_INDIVIDUAL_FROM = date(2017, 1, 1)
OTHER_INDIVIDUAL_FROM = date(2017, 4, 1)
LEGAL_ENTITY_FROM = date(2021, 4, 1)

# Paragraph 65(5): time allowed to SCBs for accounts opened in January 2017.
JANUARY_2017_END = date(2017, 1, 31)
JANUARY_2017_ALLOWED_TO = date(2017, 2, 1)

UPLOADED = Allowed(lambda value: isinstance(value, date), "uploaded, on any day")


def _new_accounts_from(x):
    if x["customer_type"] == "legal_entity":
        return LEGAL_ENTITY_FROM
    if x["is_scheduled_commercial_bank"]:
        return SCB_INDIVIDUAL_FROM
    return OTHER_INDIVIDUAL_FROM


def _reading(
    days_after_start=10,
    later_account_has_no_deadline=False,
    days_after_occasion=0,
    only_occasions_since_uploading_began=False,
):
    def read(x):
        start, opened = x["relationship_start_date"], x["opening_date"]
        new_from = _new_accounts_from(x)

        if opened >= new_from:  # paragraph 65(2)
            if later_account_has_no_deadline and opened > start + timedelta(days=10):
                return {"upload_date": UPLOADED}
            deadline = start + timedelta(days=days_after_start)
            if (
                x["customer_type"] == "individual"
                and x["is_scheduled_commercial_bank"]
                and opened <= JANUARY_2017_END
            ):
                deadline = max(deadline, JANUARY_2017_ALLOWED_TO)
            return {"upload_date": at_most(deadline)}

        # Paragraph 65(8): the periodic updation, or the receipt of updated
        # information if that is earlier. An occasion before the account was
        # opened is not one for this account.
        occasions = [
            day
            for day in (
                x.get("periodic_updation_date"),
                x.get("updated_info_received_date"),
            )
            if day is not None and day >= opened
        ]
        if only_occasions_since_uploading_began:
            occasions = [day for day in occasions if day >= new_from]
        if not occasions:
            return {}  # the duty has not yet arisen
        return {
            "upload_date": at_most(min(occasions) + timedelta(days=days_after_occasion))
        }

    return read


def _valid(x):
    start = x["relationship_start_date"]
    if x["opening_date"] < start:  # an account is itself an account-based relationship
        return False
    return all(
        x.get(name) is None or x[name] >= start
        for name in ("periodic_updation_date", "updated_info_received_date")
    )


# Every input of a probe has a value, so an occasion a probe is not about is put
# after all the others, where it does not decide the time for uploading.
LATER = date(2026, 6, 15)


def _case(kind, scb, start, opened=None, periodic=LATER, updated=LATER):
    return {
        "customer_type": kind,
        "is_scheduled_commercial_bank": scb,
        "relationship_start_date": start,
        "opening_date": start if opened is None else opened,
        "periodic_updation_date": periodic,
        "updated_info_received_date": updated,
    }


def _probes():
    probes = []
    day = timedelta(days=1)
    periodic, updated = date(2026, 3, 16), date(2026, 1, 12)

    # Each side of the dates in clauses (5) and (6), for every kind of customer
    # and bank, with each combination of occasions for uploading.
    for kind in ("individual", "legal_entity"):
        for scb in (True, False):
            for cutoff in (SCB_INDIVIDUAL_FROM, OTHER_INDIVIDUAL_FROM, LEGAL_ENTITY_FROM):
                for opened in (cutoff - day, cutoff, cutoff + day):
                    probes.append(_case(kind, scb, opened))
                    probes.append(_case(kind, scb, opened, periodic=periodic))
                    probes.append(_case(kind, scb, opened, updated=updated))
                    probes.append(
                        _case(kind, scb, opened, periodic=periodic, updated=updated)
                    )

    for kind in ("individual", "legal_entity"):
        for scb in (True, False):
            # A new relationship under the Directions; then an account opened
            # some days into it, each side of the tenth day.
            start = date(2025, 12, 1)
            for gap in (0, 1, 5, 9, 10, 11, 90):
                probes.append(_case(kind, scb, start, start + gap * day))
            # A new account of a customer from before the registry.
            probes.append(_case(kind, scb, date(2012, 5, 7), date(2025, 12, 1)))
            # A new account is not made to wait for, or excused by, an updation.
            probes.append(
                _case(kind, scb, start, periodic=periodic, updated=updated)
            )
            # Old accounts: which occasion comes first.
            old = date(2015, 6, 10)
            for received in (periodic - day, periodic, periodic + day):
                probes.append(_case(kind, scb, old, periodic=periodic, updated=received))
            # Old accounts: occasions each side of the start of uploading.
            for cutoff in (SCB_INDIVIDUAL_FROM, OTHER_INDIVIDUAL_FROM, LEGAL_ENTITY_FROM):
                for occasion in (cutoff - day, cutoff):
                    probes.append(_case(kind, scb, old, periodic=occasion))
                    probes.append(_case(kind, scb, old, updated=occasion))
                    probes.append(
                        _case(kind, scb, old, periodic=periodic, updated=occasion)
                    )
            # Old accounts: an occasion each side of the opening of the account.
            for occasion in (old - day, old):
                probes.append(_case(kind, scb, date(2010, 1, 4), old, periodic=occasion))

    # Accounts opened in January 2017, each side of the day from which ten days
    # run past 1 February, and the end of the month.
    for scb in (True, False):
        for opened in (
            date(2017, 1, 10),
            date(2017, 1, 22),
            date(2017, 1, 23),
            date(2017, 1, 24),
            date(2017, 1, 31),
            date(2017, 2, 1),
        ):
            probes.append(_case("individual", scb, opened))
    return probes


VERSIONS: list[Rule] = [
    Rule(
        id="ckycr-upload",
        record="65#2",
        cite=(
            "RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
            "paragraph 65(2) and paragraph 65(8), first sentence"
        ),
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
            "ten days counted from the day after commencement; "
            "old accounts uploaded by the day of the updation or receipt": _reading(),
            "ten days counted with the day of commencement as the first": _reading(
                days_after_start=9
            ),
            "ten days run only for the account that begins the relationship; an account "
            "opened after they have run must be uploaded but has no deadline": _reading(
                later_account_has_no_deadline=True
            ),
            "at the time of updation or receipt includes the seven days paragraph 65(8) "
            "gives for furnishing updated information": _reading(days_after_occasion=7),
            "an updation or receipt counts for an old account only once uploading had "
            "begun for its class, with the seven days of paragraph 65(8)": _reading(
                days_after_occasion=7, only_occasions_since_uploading_began=True
            ),
        },
        probes=_probes,
        valid=_valid,
        source="primary",
        notes=(
            "Uploading earlier than required is allowed. 'Or earlier, when the updated "
            "KYC information is obtained' is taken as fixing the time of the duty, not "
            "as an option to wait for the periodic updation. The time to 1 February 2017 "
            "that paragraph 65(5) gave SCBs for January 2017 accounts is applied in "
            "every reading."
        ),
    )
]
