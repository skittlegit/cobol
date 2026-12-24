from rulekit import Rule, Var, exactly

from decimal import Decimal

FORMS = ("model_form_g25a", "model_form_g25b", "substantially_similar", "other")


def own_highest_fee(x):
    return {
        "fee_disclosed": exactly(True),
        "disclosed_fee": exactly(x["fee_amount"]),
    }


def no_fee_no_amount(x):
    if x["fee_charged"]:
        return own_highest_fee(x)
    return {"fee_disclosed": exactly(False)}


def no_fee_zero_amount(x):
    if x["fee_charged"]:
        return own_highest_fee(x)
    return {"disclosed_fee": exactly(Decimal("0"))}


def valid(x):
    # A fee that is assessed is more than zero.
    return not x["fee_charged"] or x["fee_amount"] > 0


def probes():
    out = []
    for form in FORMS:
        for charged, amount in (
            (True, "0.01"),
            (True, "24.99"),
            (True, "25.00"),
            (True, "35.00"),
            (True, "35.50"),
            (True, "39.00"),
            (False, "0.00"),
            (False, "35.00"),
        ):
            out.append(
                {
                    "fee_charged": charged,
                    "fee_amount": Decimal(amount),
                    "notice_form": form,
                }
            )
    return out


VERSIONS: list[Rule] = [
    Rule(
        id="initial-notice-fee-content",
        record="1026.56(e)(1)(i)#1",
        cite="12 CFR 1026.56(e)(1)(i), with the opening words of (e)(1)",
        effective="2026-12-18",
        inputs=(
            Var("fee_charged", "bool"),
            Var("fee_amount", "amount"),
            Var("notice_form", "enum", FORMS),
        ),
        outputs=("fee_disclosed", "disclosed_fee"),
        readings={
            "where no fee is assessed the item does not apply and no amount may be stated": no_fee_no_amount,
            "where no fee is assessed the amount may be stated as zero": no_fee_zero_amount,
        },
        probes=probes,
        valid=valid,
        source="primary",
        notes=(
            "The form used does not change the outcome: the safe harbor in (e)(3) "
            "does not excuse a wrong figure (15 U.S.C. 1604(b))."
        ),
    )
]
