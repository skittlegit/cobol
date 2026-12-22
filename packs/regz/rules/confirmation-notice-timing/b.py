from rulekit import Allowed, Rule, Var, at_most, exactly

from datetime import date


def _deadline_only(x):
    return {
        "confirmation_provided": exactly(True),
        "confirmation_date": at_most(x["next_statement_date"]),
    }


def _deadline_and_after_consent(x):
    first, last = x["consent_date"], x["next_statement_date"]
    return {
        "confirmation_provided": exactly(True),
        "confirmation_date": Allowed(
            lambda day: first <= day <= last, f"from {first} to {last}"
        ),
    }


def _probes():
    pairs = [
        (date(2027, 3, 10), date(2027, 3, 10)),  # statement sent on the consent day
        (date(2027, 3, 10), date(2027, 3, 11)),
        (date(2027, 3, 10), date(2027, 3, 12)),
        (date(2027, 3, 10), date(2027, 3, 31)),
        (date(2027, 3, 10), date(2027, 4, 9)),
        (date(2027, 3, 10), date(2027, 4, 10)),
        (date(2027, 1, 31), date(2027, 2, 28)),
        (date(2028, 2, 28), date(2028, 2, 29)),
        (date(2027, 12, 31), date(2028, 1, 1)),
    ]
    return [{"consent_date": c, "next_statement_date": s} for c, s in pairs]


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
            "the confirmation is due by the day of the first statement, "
            "with no earliest day": _deadline_only,
            "the confirmation is due by the day of the first statement, and "
            "a consent can be confirmed only once given": _deadline_and_after_consent,
        },
        probes=_probes,
        # A statement sent later on the day of consent is still sent after it.
        valid=lambda x: x["next_statement_date"] >= x["consent_date"],
        source="primary",
        notes=(
            "The paragraph calls the notice 'required', so not providing it at all "
            "fails; 'may' is taken to give latitude over when, not whether."
        ),
    )
]
