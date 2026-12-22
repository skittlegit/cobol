from rulekit import ANYTHING, Allowed, Rule, Var, at_most

from datetime import date, timedelta

PROVIDED = Allowed(lambda value: isinstance(value, date), "provided, on any day")


def _reading(days_after_complaint, limit_covers_explanation):
    """An empty date fails `at_most`, so what must be provided cannot be left
    out."""

    def read(x):
        in_time = at_most(x["complaint_date"] + timedelta(days=days_after_complaint))
        return {
            "explanation_date": in_time if limit_covers_explanation else PROVIDED,
            "evidence_date": in_time if x["evidence_applicable"] else ANYTHING,
        }

    return read


def _probes():
    # Complaints whose thirty days run over months of 28, 29, 30 and 31 days
    # and over a year end, with and without applicable evidence.
    return [
        {"complaint_date": complaint, "evidence_applicable": applicable}
        for complaint in (
            date(2025, 11, 28),
            date(2025, 12, 15),
            date(2026, 1, 1),
            date(2026, 1, 31),
            date(2026, 2, 1),
            date(2026, 4, 1),
            date(2028, 2, 1),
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
            "explanation and evidence both within thirty days after the day of "
            "complaint": _reading(30, True),
            "explanation and evidence both within thirty days counting the day of "
            "complaint": _reading(29, True),
            "only evidence within thirty days after the day of complaint, explanation "
            "at any time": _reading(30, False),
            "only evidence within thirty days counting the day of complaint, "
            "explanation at any time": _reading(29, False),
        },
        probes=_probes,
        notes="Evidence supplied where it is not applicable is unconstrained.",
    )
]
