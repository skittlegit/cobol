from rulekit import Allowed, Rule, Var

# The clause compares two outputs, while an Allowed sees one value at a time.
# Each call of a reading therefore returns a linked pair: the check of
# limit_with_consent accepts any value and remembers it, and the check of
# limit_without_consent, which comes second, compares against it. Rule.broken
# checks the outputs in this order, on a new pair each time it is called. If
# limit_without_consent is checked on its own, nothing is constrained.


def _linked(compare, text):
    def reading(x):
        if not x["fee_for_service"]:
            return {}
        seen = {}

        def with_consent(value):
            seen["limit"] = value
            return True

        def without_consent(value):
            return "limit" not in seen or compare(value, seen["limit"])

        return {
            "limit_with_consent": Allowed(with_consent, "anything (sets the comparison)"),
            "limit_without_consent": Allowed(without_consent, text),
        }

    return reading


def _probes():
    # One yes/no input has only two cases; they are repeated to give six probes.
    return [{"fee_for_service": fee} for fee in (True, False) * 3]


VERSIONS: list[Rule] = [
    Rule(
        id="credit-limit-setting",
        record="1026.56(j)(3)#1",
        cite="12 CFR 1026.56(j)(3)",
        effective="2026-12-18",
        inputs=(Var("fee_for_service", "bool"),),
        outputs=("limit_with_consent", "limit_without_consent"),
        readings={
            "any difference in the limit conditions it on consent": _linked(
                lambda without, with_: without == with_, "= limit_with_consent"
            ),
            "only a lower limit for not consenting conditions it on consent": _linked(
                lambda without, with_: without >= with_, ">= limit_with_consent"
            ),
        },
        probes=_probes,
        source="primary",
    )
]
