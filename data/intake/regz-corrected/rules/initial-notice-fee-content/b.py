from rulekit import Allowed, Rule, Var, exactly

from decimal import Decimal

FORMS = ("model_form_g25a", "model_form_g25b", "substantially_similar", "other")
SAFE_HARBOR_FORMS = FORMS[:3]


def _reading(form_is_enough, zero_may_be_stated):
    def reading(x):
        if form_is_enough and x["notice_form"] in SAFE_HARBOR_FORMS:
            return {}
        if x["fee_charged"]:
            return {
                "fee_disclosed": exactly(True),
                "disclosed_fee": exactly(x["fee_amount"]),
            }
        if zero_may_be_stated:
            # None: no amount is stated at all.
            return {
                "disclosed_fee": Allowed(
                    lambda fee: fee is None or fee == 0, "= 0, or not stated"
                )
            }
        return {"fee_disclosed": exactly(False)}

    return reading


def _probes():
    cases = [
        (True, Decimal("0.01")),
        (True, Decimal("25.00")),
        (True, Decimal("25.50")),
        (True, Decimal("39.00")),
        (False, Decimal("0.00")),
        (False, Decimal("25.00")),  # amount not read
    ]
    return [
        {"fee_charged": charged, "fee_amount": amount, "notice_form": form}
        for charged, amount in cases
        for form in FORMS
    ]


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
            "a model or similar form complies whatever is filled in; "
            "with no fee, no amount may be stated": _reading(True, False),
            "a model or similar form complies whatever is filled in; "
            "with no fee, zero may be stated": _reading(True, True),
            "a model or similar form complies only if filled in correctly; "
            "with no fee, no amount may be stated": _reading(False, False),
            "a model or similar form complies only if filled in correctly; "
            "with no fee, zero may be stated": _reading(False, True),
        },
        probes=_probes,
        # A fee that is charged is more than zero.
        valid=lambda x: not x["fee_charged"] or x["fee_amount"] > 0,
        source="primary",
        notes=(
            "Stating a fee when none is charged fails under (e)(1): only applicable "
            "items are included and nothing else may be. Safe harbor: (e)(3)."
        ),
    )
]
