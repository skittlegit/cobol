from rulekit import Allowed, Reading, Rule, Var, exactly, one_of

from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal
from itertools import product
from typing import Any

FORMS = ("model_form_g25a", "model_form_g25b", "substantially_similar", "other")
SAFE_HARBOR_FORMS = ("model_form_g25a", "model_form_g25b", "substantially_similar")
PLACES = (Decimal("0.01"), Decimal("0.001"), Decimal("0.0001"))


def _exact_or_rounded(rate: Decimal) -> Allowed:
    """The rate itself, or the rate rounded to nearest at two to four decimals."""
    figures = {rate}
    for place in PLACES:
        for rounding in (ROUND_HALF_UP, ROUND_HALF_EVEN):
            figures.add(rate.quantize(place, rounding=rounding))
    return one_of(*sorted(figures))


def _reading(harbor_covers_figures: bool, may_round: bool) -> Reading:
    def reading(x: dict[str, Any]) -> dict[str, Allowed]:
        if harbor_covers_figures and x["notice_form"] in SAFE_HARBOR_FORMS:
            return {}
        if not x["rate_increase_possible"]:
            # The item is not applicable, and (e)(1) bars information the
            # paragraph does not specify.
            return {"rate_disclosed": exactly(False)}
        rate = x["increased_yearly_rate"]
        return {
            "rate_disclosed": exactly(True),
            "disclosed_rate": _exact_or_rounded(rate) if may_round else exactly(rate),
            "disclosed_rate_basis": exactly("annual"),
        }

    return reading


def _probes() -> list[dict[str, Any]]:
    cases = [
        (True, Decimal("0.01")),
        (True, Decimal("29.99")),
        (True, Decimal("29.994")),
        (True, Decimal("29.995")),
        (True, Decimal("29.985")),
        (True, Decimal("29.9999")),
        (False, Decimal("0")),
        (False, Decimal("29.99")),  # the rate is not read when no increase is possible
    ]
    return [
        {
            "rate_increase_possible": possible,
            "increased_yearly_rate": rate,
            "notice_form": form,
        }
        for (possible, rate), form in product(cases, FORMS)
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="initial-notice-rate-content",
        record="1026.56(e)(1)(ii)#1",
        cite="12 CFR 1026.56(e)(1)(ii), with (e)(1) and (e)(3)",
        effective="2026-12-18",
        inputs=(
            Var("rate_increase_possible", "bool"),
            Var("increased_yearly_rate", "pct"),
            Var("notice_form", "enum", FORMS),
        ),
        outputs=("rate_disclosed", "disclosed_rate", "disclosed_rate_basis"),
        readings={
            "safe harbor covers the form only, figures must be right; "
            "annual rate stated exactly": _reading(False, False),
            "safe harbor covers the form only, figures must be right; "
            "annual rate may be rounded to two or more decimals": _reading(False, True),
            "safe harbor covers all content; "
            "annual rate stated exactly": _reading(True, False),
            "safe harbor covers all content; "
            "annual rate may be rounded to two or more decimals": _reading(True, True),
        },
        probes=_probes,
        valid=lambda x: not x["rate_increase_possible"] or x["increased_yearly_rate"] > 0,
        source="primary",
    )
]
