from rulekit import Allowed, Reading, Rule, Var

from typing import Any


def _reading(any_difference: bool) -> Reading:
    """The clause relates two outputs, but an Allowed sees one value at a time.

    So the two tests made for one set of inputs share `seen`: the first notes
    limit_with_consent and always passes, the second compares with it.
    Rule.broken tests outputs in the order of the returned dict, so the first
    always runs before the second. A limit_without_consent tested on its own
    passes.
    """

    def reading(x: dict[str, Any]) -> dict[str, Allowed]:
        if not x["fee_for_service"]:
            return {}
        seen: dict[str, Any] = {}

        def note_with_consent(value: Any) -> bool:
            seen["with"] = value
            return True

        def compare_without_consent(value: Any) -> bool:
            if "with" not in seen:
                return True
            if any_difference:
                return value == seen["with"]
            return value >= seen["with"]

        sign = "=" if any_difference else ">="
        return {
            "limit_with_consent": Allowed(note_with_consent, "anything"),
            "limit_without_consent": Allowed(
                compare_without_consent, f"{sign} limit_with_consent"
            ),
        }

    return reading


def _probes() -> list[dict[str, Any]]:
    # Only two distinct inputs exist; they are repeated to give the six
    # probes the task asks for.
    return [{"fee_for_service": fee} for fee in (True, False)] * 3


VERSIONS: list[Rule] = [
    Rule(
        id="credit-limit-setting",
        record="1026.56(j)(3)#1",
        cite="12 CFR 1026.56(j)(3)",
        effective="2026-12-18",
        inputs=(Var("fee_for_service", "bool"),),
        outputs=("limit_with_consent", "limit_without_consent"),
        readings={
            "any difference in the limit conditions it on consent": _reading(True),
            "only a lower limit without consent conditions it on consent": _reading(False),
        },
        probes=_probes,
        source="primary",
        notes=(
            "The constraint is between the two outputs; limit_without_consent "
            "is checked against the limit_with_consent tested just before it."
        ),
    )
]
