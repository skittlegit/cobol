"""late-charge."""

from __future__ import annotations

from typing import Any

from common import ANCHOR, CC_2022, CC_2022_FROM, CC_2025
from rulekit import ANYTHING, Allowed, Rule, Var, at_most, by_counting, dec, passed

CC_2026 = f"{CC_2025}, as amended on 2026-04-27 (RBI/2026-27/29)"


def late_charge(effective: str, cite: str, source: str = "primary") -> Rule:
    """23(5) (9(b)(v) before): penal charges only when more than three days
    past due, counted from the due date, and only on the amount outstanding
    after it, not the total amount due. Days past due are computed from the
    due date "as specified under" the income recognition norms, whose own
    illustration makes an account overdue at the day-end of the due date; so
    "more than three days" may be reached three days after it (A3). Both
    countings are readings."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        if not passed(x["days_past_due"], 3, c) or x["outstanding"] == 0:
            # Not levied: a credit to the cardholder is not a charge levied.
            return {"charge": at_most(dec(0))}
        return {"charge": ANYTHING}

    return Rule(
        id="late-charge",
        record="CC-09b-v",
        cite=cite,
        effective=effective,
        inputs=(
            Var("days_past_due", "int"),
            Var("outstanding", "amount"),
            Var("total_due", "amount"),
        ),
        outputs=("charge",),
        readings=by_counting(required),
        probes=lambda: [
            {"days_past_due": dpd, "outstanding": out, "total_due": out + extra}
            for dpd in range(7)
            for out in (dec(0), dec("100.00"), dec("2500.50"))
            for extra in (dec(0), dec("1000.00"))
        ],
        valid=lambda x: x["outstanding"] <= x["total_due"],
        invariant_to=("total_due",),
        marks={"days_past_due": (3,)},
        provisos={
            "only when past due for more than three days": "days_past_due",
            "only to the outstanding amount": "outstanding",
            "not the Total Amount Due": "total_due",
        },
        source=source,
    )


VERSIONS = [
    late_charge(CC_2022_FROM, f"{CC_2022}, para 9(b)(v)"),
    late_charge(ANCHOR, f"{CC_2025}, para 23(5)"),
    late_charge("2027-04-01", f"{CC_2026}, para 23(5)", source="secondary"),
]
