from rulekit import Rule, Var, exactly

METHODS = ("written", "oral", "electronic", "none")

INPUTS = (Var("consent_method", "enum", METHODS),)


def _directly_before_oral_or_electronic_consent(x):
    if x["consent_method"] in ("oral", "electronic"):
        return {"notice_point": exactly("directly_before_consent")}
    return {}


def _probes():
    # There are only four possible inputs; the two that the text constrains
    # are repeated to reach the six probes asked for.
    return [
        {"consent_method": method} for method in METHODS + ("oral", "electronic")
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="initial-notice-consent-timing",
        record="1026.56(d)(1)(ii)#1",
        cite="12 CFR 1026.56(d)(1)(ii)",
        effective="2026-12-18",
        inputs=INPUTS,
        outputs=("notice_point",),
        readings={
            "notice_directly_before_oral_or_electronic_consent": (
                _directly_before_oral_or_electronic_consent
            ),
        },
        probes=_probes,
        source="primary",
        notes="Written consent, or none, is outside this paragraph.",
    )
]
