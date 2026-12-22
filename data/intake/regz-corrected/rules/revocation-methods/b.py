from rulekit import Rule, Var, exactly

from itertools import product

INPUTS = (
    Var("consent_in_writing", "bool"),
    Var("consent_orally", "bool"),
    Var("consent_electronically", "bool"),
)

PAIRS = (
    ("consent_in_writing", "revoke_in_writing"),
    ("consent_orally", "revoke_orally"),
    ("consent_electronically", "revoke_electronically"),
)


def _every_consent_method_also_revokes(x):
    # Further ways to revoke, beyond those for consenting, are not forbidden.
    return {revoke: exactly(True) for consent, revoke in PAIRS if x[consent]}


def _probes():
    names = [var.name for var in INPUTS]
    return [dict(zip(names, values)) for values in product((True, False), repeat=3)]


VERSIONS: list[Rule] = [
    Rule(
        id="revocation-methods",
        record="1026.56(c)#2",
        cite="12 CFR 1026.56(c)",
        effective="2026-12-18",
        inputs=INPUTS,
        outputs=("revoke_in_writing", "revoke_orally", "revoke_electronically"),
        readings={
            "every_method_open_for_consent_is_open_for_revoking": (
                _every_consent_method_also_revokes
            ),
        },
        probes=_probes,
        source="primary",
    )
]
