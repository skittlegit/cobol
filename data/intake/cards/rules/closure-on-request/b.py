from rulekit import Rule, Var, at_most, exactly

from decimal import Decimal
from itertools import product

# The most working days after the day of the request, before the days the
# cardholder took to clear the dues are added back.
COUNTING = {
    "the seven working days start after the day the request was received": 7,
    "the day the request was received is the first of the seven working days": 6,
}

# What "subject to payment of all dues" does while dues are unpaid.
DUES = {
    "unpaid dues release the card-issuer from closing": False,
    "unpaid dues forbid the closure": True,
}


def make_reading(most_days, dues_forbid_closure):
    def reading(x):
        if x["dues_unpaid"] > 0:
            if dues_forbid_closure:
                return {"account_closed": exactly(False)}
            return {}
        return {
            "account_closed": exactly(True),
            "working_days_to_close": at_most(
                most_days + x["working_days_to_clear_dues"]
            ),
        }

    return reading


READINGS = {
    f"{counting}; {dues}": make_reading(days, forbid)
    for (counting, days), (dues, forbid) in product(COUNTING.items(), DUES.items())
}


def probes():
    return [
        {"dues_unpaid": Decimal(dues), "working_days_to_clear_dues": days}
        for dues, days in product(
            ("0", "0.01", "2500.00"), (0, 1, 2, 6, 7, 8, 30)
        )
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="closure-on-request",
        record="19#1",
        cite=(
            "Paragraph 19 and its Explanation, RBI (Commercial Banks - Credit Cards "
            "and Debit Cards: Issuance and Conduct) Directions, 2025"
        ),
        effective="2025-11-28",
        inputs=(
            Var("dues_unpaid", "amount"),
            Var("working_days_to_clear_dues", "int"),
        ),
        outputs=("account_closed", "working_days_to_close"),
        readings=READINGS,
        probes=probes,
        valid=lambda x: x["dues_unpaid"] >= 0 and x["working_days_to_clear_dues"] >= 0,
        source="primary",
        notes=(
            "The output counts every working day since the request, so the days the "
            "cardholder took to clear the dues are added to the limit."
        ),
    )
]
