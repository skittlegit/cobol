from rulekit import Rule, Var, exactly


def _described_manner_must_work(x):
    if not x["manner_in_revocation_notice"]:
        return {}
    return {"revocation_accepted": exactly(True)}


def _probes():
    # One yes/no input has only two cases; they are repeated to give six probes.
    return [
        {"manner_in_revocation_notice": described} for described in (True, False) * 3
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="revocation-request",
        record="1026.56(g)#2",
        cite="12 CFR 1026.56(g)",
        effective="2026-12-18",
        inputs=(Var("manner_in_revocation_notice", "bool"),),
        outputs=("revocation_accepted",),
        readings={
            "revocation in a manner the notice describes must be accepted; "
            "accepting other manners is allowed": _described_manner_must_work,
        },
        probes=_probes,
        source="primary",
    )
]
