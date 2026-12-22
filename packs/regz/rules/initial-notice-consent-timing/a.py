from rulekit import Allowed, Rule, Var, exactly

from typing import Any

METHODS = ("written", "oral", "electronic", "none")


def _directly_before(x: dict[str, Any]) -> dict[str, Allowed]:
    if x["consent_method"] in ("oral", "electronic"):
        return {"notice_point": exactly("directly_before_consent")}
    return {}


def _probes() -> list[dict[str, Any]]:
    # The only input has four values, so two are repeated to make six probes.
    return [{"consent_method": method} for method in METHODS + ("oral", "electronic")]


VERSIONS: list[Rule] = [
    Rule(
        id="initial-notice-consent-timing",
        record="1026.56(d)(1)(ii)#1",
        cite="12 CFR 1026.56(d)(1)(ii)",
        effective="2026-12-18",
        inputs=(Var("consent_method", "enum", METHODS),),
        outputs=("notice_point",),
        readings={"immediately_prior_means_directly_before_consent": _directly_before},
        probes=_probes,
        source="primary",
    )
]
