from rulekit import Rule, Var, exactly

from itertools import product

INPUTS = (
    "aadhaar_details_used",
    "new_otp_authentication_done",
    "other_vcip_steps_completed",
)


def whole_process_only_where_aadhaar_used(x):
    if x["aadhaar_details_used"] and not (
        x["new_otp_authentication_done"] and x["other_vcip_steps_completed"]
    ):
        return {"identification_accepted": exactly(False)}
    return {}


def other_steps_needed_in_every_vcip(x):
    if not x["other_vcip_steps_completed"]:
        return {"identification_accepted": exactly(False)}
    if x["aadhaar_details_used"] and not x["new_otp_authentication_done"]:
        return {"identification_accepted": exactly(False)}
    return {}


def probes():
    return [
        dict(zip(INPUTS, values)) for values in product((True, False), repeat=3)
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="otp-ekyc-vcip-conversion",
        record="25#10",
        cite=(
            "RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
            "paragraph 25(6)"
        ),
        effective="2025-11-28",
        inputs=tuple(Var(name, "bool") for name in INPUTS),
        outputs=("identification_accepted",),
        readings={
            "whole_process_only_where_aadhaar_used": (
                whole_process_only_where_aadhaar_used
            ),
            "other_steps_needed_in_every_vcip": other_steps_needed_in_every_vcip,
        },
        probes=probes,
        source="primary",
        notes=(
            "The sentence speaks only of a V-CIP that uses Aadhaar details. The "
            "second reading adds that a V-CIP short of paragraph 27's steps is "
            "not identification 'as per paragraphs 26 and 27' at all."
        ),
    )
]
