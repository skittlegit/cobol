from rulekit import Rule, Var, exactly


def _described_manner_must_work(x):
    if not x["manner_in_initial_notice"]:
        return {}
    return {"consent_accepted": exactly(True)}


def _probes():
    # One yes/no input has only two cases; they are repeated to give six probes.
    return [{"manner_in_initial_notice": described} for described in (True, False) * 3]


VERSIONS: list[Rule] = [
    Rule(
        id="consent-request",
        record="1026.56(g)#1",
        cite="12 CFR 1026.56(g)",
        effective="2026-12-18",
        inputs=(Var("manner_in_initial_notice", "bool"),),
        outputs=("consent_accepted",),
        readings={
            "consent in a manner the notice describes must be accepted; "
            "the text does not settle other manners": _described_manner_must_work,
        },
        probes=_probes,
        source="primary",
    )
]
