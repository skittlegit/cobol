from rulekit import Allowed, Rule, Var, exactly

from typing import Any


def _described_manner_suffices(x: dict[str, Any]) -> dict[str, Allowed]:
    if x["manner_in_initial_notice"]:
        return {"consent_accepted": exactly(True)}
    return {}


def _described_manner_is_exclusive(x: dict[str, Any]) -> dict[str, Allowed]:
    return {"consent_accepted": exactly(bool(x["manner_in_initial_notice"]))}


def _probes() -> list[dict[str, Any]]:
    # Only two distinct inputs exist; they are repeated to give the six
    # probes the task asks for.
    return [{"manner_in_initial_notice": described} for described in (True, False)] * 3


VERSIONS: list[Rule] = [
    Rule(
        id="consent-request",
        record="1026.56(g)#1",
        cite="12 CFR 1026.56(g)",
        effective="2026-12-18",
        inputs=(Var("manner_in_initial_notice", "bool"),),
        outputs=("consent_accepted",),
        readings={
            "a described manner must be accepted, others are left to the issuer": (
                _described_manner_suffices
            ),
            "consent may be given only in a described manner": (
                _described_manner_is_exclusive
            ),
        },
        probes=_probes,
        source="primary",
    )
]
