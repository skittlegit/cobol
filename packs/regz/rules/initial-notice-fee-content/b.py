from rulekit import Allowed, Rule, Var, exactly

from decimal import Decimal
from typing import Any

D = Decimal

FORMS = ("model_form_g25a", "model_form_g25b", "substantially_similar", "other")


def _own_highest_fee(x: dict[str, Any]) -> dict[str, Allowed]:
    if x["fee_charged"]:
        return {
            "fee_disclosed": exactly(True),
            "disclosed_fee": exactly(x["fee_amount"]),
        }
    # (e)(1): the notice holds only applicable items, and there is no fee.
    return {"fee_disclosed": exactly(False)}


def _valid(x: dict[str, Any]) -> bool:
    return not x["fee_charged"] or (
        x["fee_amount"] is not None and x["fee_amount"] > 0
    )


def _probes() -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for form in FORMS:
        for amount in ("0.01", "25.00", "35.00", "38.50"):
            out.append(
                {"fee_charged": True, "fee_amount": D(amount), "notice_form": form}
            )
        out.append(
            {"fee_charged": False, "fee_amount": D("0.00"), "notice_form": form}
        )
    return out


VERSIONS: list[Rule] = [
    Rule(
        id="initial-notice-fee-content",
        record="1026.56(e)(1)(i)#1",
        cite="12 CFR 1026.56(e)(1)(i)",
        effective="2026-12-18",
        inputs=(
            Var("fee_charged", "bool"),
            Var("fee_amount", "amount"),
            Var("notice_form", "enum", FORMS),
        ),
        outputs=("fee_disclosed", "disclosed_fee"),
        readings={
            "the notice states the card issuer's own highest fee, whatever the "
            "form, and states no fee where none is charged": _own_highest_fee,
        },
        probes=_probes,
        valid=_valid,
        source="primary",
    )
]
