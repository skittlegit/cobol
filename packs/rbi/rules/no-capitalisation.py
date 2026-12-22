"""no-capitalisation."""

from __future__ import annotations

from common import ANCHOR, CC_2022, CC_2025
from rulekit import Rule, Var, dec


def no_capitalisation(effective: str, cite: str) -> Rule:
    """23(2) (9(b)(ii) before): no interest or other charges on unpaid
    taxes, levies and charges."""
    return Rule(
        id="no-capitalisation",
        record="CC-09b-ii",
        cite=cite,
        effective=effective,
        inputs=(Var("balance", "amount"), Var("unpaid_charges", "amount")),
        outputs=("interest",),
        readings={"no interest on unpaid charges": lambda x: {}},
        probes=lambda: [
            {"balance": b, "unpaid_charges": c}
            for b in (dec(0), dec("100.00"), dec("10000.00"))
            for c in (dec(0), dec("50.00"), dec("590.00"))
        ],
        invariant_to=("unpaid_charges",),
        invariant_outputs=("interest",),
        omitted=(
            (
                "no negative amortisation of the minimum amount due: it needs the "
                "program's own interest figure, which the rule does not see"
            ),
        ),
    )


VERSIONS = [
    # The 2022 MD's FAQ (Q7) put 9(b)(ii) into effect on 2022-10-01.
    no_capitalisation("2022-10-01", f"{CC_2022}, para 9(b)(ii)"),
    no_capitalisation(ANCHOR, f"{CC_2025}, para 23(2)"),
]
