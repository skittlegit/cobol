from rulekit import Rule, Var, exactly

from itertools import product


def _reading(steps_needed_without_aadhaar):
    def reading(x):
        steps_missing = not x["other_vcip_steps_completed"]
        if x["aadhaar_details_used"]:
            incomplete = steps_missing or not x["new_otp_authentication_done"]
        else:
            incomplete = steps_needed_without_aadhaar and steps_missing
        if incomplete:
            return {"identification_accepted": exactly(False)}
        return {}

    return reading


def probes():
    names = (
        "aadhaar_details_used",
        "new_otp_authentication_done",
        "other_vcip_steps_completed",
    )
    return [dict(zip(names, values)) for values in product((True, False), repeat=3)]


VERSIONS: list[Rule] = [
    Rule(
        id="otp-ekyc-vcip-conversion",
        record="25#10",
        cite="RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
        "paragraph 25(6)",
        effective="2025-11-28",
        inputs=(
            Var("aadhaar_details_used", "bool"),
            Var("new_otp_authentication_done", "bool"),
            Var("other_vcip_steps_completed", "bool"),
        ),
        outputs=("identification_accepted",),
        readings={
            "the entire process is demanded by this clause only where Aadhaar details "
            "are used": _reading(steps_needed_without_aadhaar=False),
            "every V-CIP must complete the paragraph 27 process; Aadhaar details add "
            "the fresh OTP": _reading(steps_needed_without_aadhaar=True),
        },
        probes=probes,
        source="primary",
    )
]
