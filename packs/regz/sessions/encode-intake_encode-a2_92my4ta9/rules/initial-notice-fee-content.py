from rulekit import Allowed, Reading, Rule, Var, exactly

from decimal import Decimal
from itertools import product
from typing import Any

FORMS = ("model_form_g25a", "model_form_g25b", "substantially_similar", "other")
SAFE_HARBOR_FORMS = ("model_form_g25a", "model_form_g25b", "substantially_similar")

# disclosed_fee is read only when fee_disclosed is true, so None is accepted.
_ZERO_IF_STATED = Allowed(lambda value: value is None or value == 0, "= 0 if stated")


def _reading(harbor_covers_figures: bool, zero_may_be_stated: bool) -> Reading:
    def reading(x: dict[str, Any]) -> dict[str, Allowed]:
        if harbor_covers_figures and x["notice_form"] in SAFE_HARBOR_FORMS:
            return {}
        if x["fee_charged"]:
            return {
                "fee_disclosed": exactly(True),
                "disclosed_fee": exactly(x["fee_amount"]),
            }
        # No fee: the item is not applicable, and (e)(1) bars information the
        # paragraph does not specify.
        if zero_may_be_stated:
            return {"disclosed_fee": _ZERO_IF_STATED}
        return {"fee_disclosed": exactly(False)}

    return reading


def _probes() -> list[dict[str, Any]]:
    cases = [
        (True, Decimal("0.01")),
        (True, Decimal("25.00")),
        (True, Decimal("35.50")),
        (False, Decimal("0")),
        (False, Decimal("25.00")),  # the amount is not read when no fee is charged
    ]
    return [
        {"fee_charged": charged, "fee_amount": amount, "notice_form": form}
        for (charged, amount), form in product(cases, FORMS)
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="initial-notice-fee-content",
        record="1026.56(e)(1)(i)#1",
        cite="12 CFR 1026.56(e)(1)(i), with (e)(1) and (e)(3)",
        effective="2026-12-18",
        inputs=(
            Var("fee_charged", "bool"),
            Var("fee_amount", "amount"),
            Var("notice_form", "enum", FORMS),
        ),
        outputs=("fee_disclosed", "disclosed_fee"),
        readings={
            "safe harbor covers the form only, figures must be right; "
            "with no fee, no amount may be stated": _reading(False, False),
            "safe harbor covers the form only, figures must be right; "
            "with no fee, a zero amount may be stated": _reading(False, True),
            "safe harbor covers all content; "
            "with no fee, no amount may be stated": _reading(True, False),
            "safe harbor covers all content; "
            "with no fee, a zero amount may be stated": _reading(True, True),
        },
        probes=_probes,
        valid=lambda x: not x["fee_charged"] or x["fee_amount"] > 0,
        source="primary",
    )
]
