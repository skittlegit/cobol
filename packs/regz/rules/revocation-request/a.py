from rulekit import Allowed, Rule, Var, exactly

from typing import Any


def _described_manner_suffices(x: dict[str, Any]) -> dict[str, Allowed]:
    if x["manner_in_revocation_notice"]:
        return {"revocation_accepted": exactly(True)}
    # Accepting a revocation made another way is kinder than the text demands,
    # and refusing it is not forbidden by this clause.
    return {}


def _probes() -> list[dict[str, Any]]:
    # Only two distinct inputs exist; they are repeated to give the six
    # probes the task asks for.
    return [{"manner_in_revocation_notice": described} for described in (True, False)] * 3


VERSIONS: list[Rule] = [
    Rule(
        id="revocation-request",
        record="1026.56(g)#2",
        cite="12 CFR 1026.56(g)",
        effective="2026-12-18",
        inputs=(Var("manner_in_revocation_notice", "bool"),),
        outputs=("revocation_accepted",),
        readings={
            "a revocation made in a described manner must be accepted": (
                _described_manner_suffices
            ),
        },
        probes=_probes,
        source="primary",
    )
]
