from rulekit import Allowed, Rule, Var, exactly

from datetime import date, timedelta
from typing import Any


def _by_first_statement(x: dict[str, Any]) -> dict[str, Allowed]:
    # "no later than the first periodic statement": the day of the statement is
    # itself in time. The text sets no earliest day, so none is imposed.
    deadline = x["next_statement_date"]
    return {
        "confirmation_provided": exactly(True),
        "confirmation_date": Allowed(
            lambda value: value <= deadline, f"on or before {deadline}"
        ),
    }


def _probes() -> list[dict[str, Any]]:
    consent = date(2027, 1, 15)
    cases = [(consent, consent + timedelta(days=n)) for n in (0, 1, 2, 17, 30, 31)]
    cases += [
        (date(2026, 12, 18), date(2026, 12, 31)),
        (date(2026, 12, 31), date(2027, 1, 1)),
        (date(2028, 2, 28), date(2028, 2, 29)),
        (date(2028, 2, 29), date(2028, 3, 1)),
    ]
    return [{"consent_date": c, "next_statement_date": s} for c, s in cases]


VERSIONS: list[Rule] = [
    Rule(
        id="confirmation-notice-timing",
        record="1026.56(d)(2)#1",
        cite="12 CFR 1026.56(d)(2)",
        effective="2026-12-18",
        inputs=(
            Var("consent_date", "date"),
            Var("next_statement_date", "date"),
        ),
        outputs=("confirmation_provided", "confirmation_date"),
        readings={
            "notice is required, by the day the first statement after consent is sent": (
                _by_first_statement
            ),
        },
        probes=_probes,
        valid=lambda x: x["next_statement_date"] >= x["consent_date"],
        source="primary",
        notes=(
            "The paragraph sets only a latest day; a confirmation dated before "
            "the consent is not constrained here."
        ),
    )
]
