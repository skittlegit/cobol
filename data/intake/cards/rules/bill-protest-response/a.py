"""The response owed to a cardholder who protests a bill."""

from datetime import date, timedelta

from rulekit import Allowed, Rule, Var, at_most

_PROVIDED = Allowed(lambda value: value is not None, "provided, on any day")


def _reading(last_day_offset, explanation_has_limit):
    # at_most rejects None, so a missing response breaks it too.
    def reading(x):
        in_time = at_most(x["complaint_date"] + timedelta(days=last_day_offset))
        required = {"explanation_date": in_time if explanation_has_limit else _PROVIDED}
        if x["evidence_applicable"]:
            required["evidence_date"] = in_time
        return required

    return reading


def _probes():
    return [
        {"complaint_date": complaint, "evidence_applicable": applicable}
        for complaint in (
            date(2026, 1, 1),
            date(2026, 1, 30),
            date(2026, 1, 31),
            date(2026, 2, 28),
            date(2026, 4, 15),
            date(2026, 12, 2),
            date(2028, 1, 30),
        )
        for applicable in (True, False)
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="bill-protest-response",
        record="25#2",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 25"
        ),
        effective="2025-11-28",
        inputs=(
            Var("complaint_date", "date"),
            Var("evidence_applicable", "bool"),
        ),
        outputs=("explanation_date", "evidence_date"),
        readings={
            "30 days, counted from the day after the complaint, for explanation "
            "and evidence": _reading(30, True),
            "30 days, counting the complaint day as the first, for explanation "
            "and evidence": _reading(29, True),
            "30 days, counted from the day after the complaint, for evidence only; "
            "the explanation has no time limit": _reading(30, False),
            "30 days, counting the complaint day as the first, for evidence only; "
            "the explanation has no time limit": _reading(29, False),
        },
        probes=_probes,
        source="primary",
        notes="Evidence given where none is applicable is allowed.",
    )
]
