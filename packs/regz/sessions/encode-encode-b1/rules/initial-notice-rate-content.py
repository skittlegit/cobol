from rulekit import Allowed, Rule, Var, exactly

from decimal import Decimal
from typing import Any

D = Decimal

FORMS = ("model_form_g25a", "model_form_g25b", "substantially_similar", "other")
TOLERANCE = Decimal("0.125")  # 12 CFR 1026.14(a), both ends included


def _annual_rate_within_tolerance(x: dict[str, Any]) -> dict[str, Allowed]:
    if x["rate_increase_possible"]:
        low = x["increased_yearly_rate"] - TOLERANCE
        high = x["increased_yearly_rate"] + TOLERANCE
        return {
            "rate_disclosed": exactly(True),
            "disclosed_rate": Allowed(
                lambda value: low <= value <= high, f"from {low} to {high}"
            ),
            "disclosed_rate_basis": exactly("annual"),
        }
    # (e)(1): the notice holds only applicable items, and there is no increase.
    return {"rate_disclosed": exactly(False)}


def _valid(x: dict[str, Any]) -> bool:
    return not x["rate_increase_possible"] or (
        x["increased_yearly_rate"] is not None and x["increased_yearly_rate"] > 0
    )


def _probes() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for form in FORMS:
        # Whole, two-decimal and unrounded rates, and rates an eighth of a
        # point, and just more, from a whole figure.
        for rate in (
            "29.99", "30", "29.875", "29.874", "30.125", "30.126",
            "29.98995", "0.10",
        ):
            out.append(
                {
                    "rate_increase_possible": True,
                    "increased_yearly_rate": D(rate),
                    "notice_form": form,
                }
            )
        out.append(
            {
                "rate_increase_possible": False,
                "increased_yearly_rate": D("0"),
                "notice_form": form,
            }
        )
    return out


VERSIONS: list[Rule] = [
    Rule(
        id="initial-notice-rate-content",
        record="1026.56(e)(1)(ii)#1",
        cite="12 CFR 1026.56(e)(1)(ii)",
        effective="2026-12-18",
        inputs=(
            Var("rate_increase_possible", "bool"),
            Var("increased_yearly_rate", "pct"),
            Var("notice_form", "enum", FORMS),
        ),
        outputs=("rate_disclosed", "disclosed_rate", "disclosed_rate_basis"),
        readings={
            "the notice states the card issuer's own increased rate as an "
            "annual percentage rate within 0.125 of a point, whatever the "
            "form, and states no increased rate where none may be imposed": (
                _annual_rate_within_tolerance
            ),
        },
        probes=_probes,
        valid=_valid,
        source="primary",
    )
]
