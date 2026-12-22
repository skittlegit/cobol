from rulekit import Rule, Var, at_most, exactly

from decimal import Decimal
from itertools import product

WORKING_DAYS = 7


def _reading(dues_bar_closure, receipt_day_counts):
    def read(x):
        if x["dues_unpaid"] > 0:
            return {"account_closed": exactly(False)} if dues_bar_closure else {}
        # The days the cardholder took to clear the dues are left out of the
        # seven, so they are added to the total the issuer may take.
        allowed = WORKING_DAYS + x["working_days_to_clear_dues"]
        if receipt_day_counts:
            allowed -= 1
        return {
            "account_closed": exactly(True),
            "working_days_to_close": at_most(allowed),
        }

    return read


def _probes():
    return [
        {"dues_unpaid": Decimal(dues), "working_days_to_clear_dues": days}
        for dues, days in product(("0", "0.01", "5000.00"), (0, 1, 2, 6, 7, 8, 20))
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="closure-on-request",
        record="19#1",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 19 and its Explanation"
        ),
        effective="2025-11-28",
        inputs=(
            Var("dues_unpaid", "amount"),
            Var("working_days_to_clear_dues", "int"),
        ),
        outputs=("account_closed", "working_days_to_close"),
        readings={
            "unpaid dues excuse closure; the seven days start the working day after receipt": _reading(
                False, False
            ),
            "unpaid dues excuse closure; the day of receipt is the first of the seven": _reading(
                False, True
            ),
            "unpaid dues forbid closure; the seven days start the working day after receipt": _reading(
                True, False
            ),
            "unpaid dues forbid closure; the day of receipt is the first of the seven": _reading(
                True, True
            ),
        },
        probes=_probes,
        valid=lambda x: (
            x["dues_unpaid"] >= 0 and x["working_days_to_clear_dues"] >= 0
        ),
        source="primary",
        notes="Closing sooner than the text requires is kinder and allowed.",
    )
]
