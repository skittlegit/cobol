from rulekit import Rule, Var, at_most, exactly

from datetime import date, timedelta

INPUTS = (
    Var("fee_assessed", "bool"),
    Var("fee_date", "date"),
)


def _reading(days_before):
    def reading(x):
        if not x["fee_assessed"]:
            return {}
        return {
            "notice_provided": exactly(True),
            "notice_date": at_most(x["fee_date"] - timedelta(days=days_before)),
        }

    return reading


def _probes():
    return [
        {"fee_assessed": assessed, "fee_date": fee_date}
        for assessed in (True, False)
        for fee_date in (
            date(2027, 3, 1),
            date(2027, 3, 2),
            date(2028, 2, 29),
            date(2028, 1, 1),
        )
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="initial-notice-fee-timing",
        record="1026.56(d)(1)(i)#1",
        cite="12 CFR 1026.56(d)(1)(i)",
        effective="2026-12-18",
        inputs=INPUTS,
        outputs=("notice_provided", "notice_date"),
        readings={
            "earlier_on_the_same_day_is_prior": _reading(0),
            "prior_means_an_earlier_day": _reading(1),
        },
        probes=_probes,
        source="primary",
        notes=(
            "Dates do not show the order of events within a day, so a notice on "
            "the day of the fee may or may not have come before it."
        ),
    )
]
