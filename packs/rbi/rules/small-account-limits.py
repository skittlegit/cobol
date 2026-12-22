"""small-account-limits."""

from __future__ import annotations

from typing import Any

from common import ANCHOR, KYC_2025, LAKH
from rulekit import ANYTHING, CENT, Allowed, Rule, Var, amounts_around, dec, exactly


def small_account_limits(effective: str, cite: str) -> Rule:
    """28(1)-(3) with 28(4)(iv): before a transaction in a small account,
    credits in the financial year stay within one lakh, withdrawals and
    transfers in the month within 10,000, and the balance within 50,000,
    except that the balance limit is not applied to Government grants,
    welfare benefits and payments against procurements."""

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        a = x["amount"]
        if x["txn"] == "credit":
            over_year = x["fy_credits"] + a > LAKH
            over_balance = x["balance"] + a > dec(50000) and not x["govt_credit"]
            if over_year or over_balance:
                return {"allowed": exactly(False)}
        elif x["month_withdrawals"] + a > dec(10000):
            return {"allowed": exactly(False)}
        return {"allowed": ANYTHING}

    def probes() -> list[dict[str, Any]]:
        base = {
            "fy_credits": dec(0),
            "month_withdrawals": dec(0),
            "balance": dec(0),
            "govt_credit": False,
        }
        out = []
        for amount in (CENT, dec(500)):
            for f in amounts_around(LAKH - amount, LAKH):
                out.append({**base, "txn": "credit", "amount": amount, "fy_credits": f})
            for b in amounts_around(dec(50000) - amount, dec(50000)):
                for g in (False, True):
                    out.append(
                        {
                            **base,
                            "txn": "credit",
                            "amount": amount,
                            "balance": b,
                            "govt_credit": g,
                        }
                    )
            for w in amounts_around(dec(10000) - amount, dec(10000)):
                out.append(
                    {
                        **base,
                        "txn": "withdrawal",
                        "amount": amount,
                        "month_withdrawals": w,
                    }
                )
        return out

    return Rule(
        id="small-account-limits",
        record="KYC-small-account-limits",
        cite=cite,
        effective=effective,
        inputs=(
            Var("txn", "enum", ("credit", "withdrawal")),
            Var("amount", "amount"),
            Var("fy_credits", "amount"),
            Var("month_withdrawals", "amount"),
            Var("balance", "amount"),
            Var("govt_credit", "bool"),
        ),
        outputs=("allowed",),
        readings={"each limit, not exceeded": required},
        provisos={
            "Provided that the bank shall not consider this limit on balance": "govt_credit"
        },
        probes=probes,
        valid=lambda x: x["amount"] > 0,
        marks={
            "fy_credits": (LAKH,),
            "month_withdrawals": (dec(10000),),
            "balance": (dec(50000),),
        },
        edges=("fy_credits", "month_withdrawals", "balance"),
        omitted=(
            (
                "28(4)(ix): withdrawals from an account no longer eligible: a "
                "permission, not a requirement"
            ),
        ),
    )


VERSIONS = [small_account_limits(ANCHOR, f"{KYC_2025}, para 28(1)")]
