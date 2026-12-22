from rulekit import Allowed, Rule, Var, exactly

from itertools import product
from typing import Any

PAIRS = (
    ("consent_in_writing", "revoke_in_writing"),
    ("consent_orally", "revoke_orally"),
    ("consent_electronically", "revoke_electronically"),
)


def _same_methods(x: dict[str, Any]) -> dict[str, Allowed]:
    # A further way to revoke is kinder than the text asks, so it is allowed.
    return {revoke: exactly(True) for consent, revoke in PAIRS if x[consent]}


def _probes() -> list[dict[str, Any]]:
    names = [consent for consent, _ in PAIRS]
    return [dict(zip(names, values)) for values in product((True, False), repeat=3)]


VERSIONS: list[Rule] = [
    Rule(
        id="revocation-methods",
        record="1026.56(c)#2",
        cite="12 CFR 1026.56(c)",
        effective="2026-12-18",
        inputs=tuple(Var(consent, "bool") for consent, _ in PAIRS),
        outputs=tuple(revoke for _, revoke in PAIRS),
        readings={"every_method_open_for_consent_is_open_for_revocation": _same_methods},
        probes=_probes,
        source="primary",
    )
]
