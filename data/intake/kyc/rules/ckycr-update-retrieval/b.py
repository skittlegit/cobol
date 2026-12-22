from rulekit import Allowed, Rule, Var, exactly

from typing import Any


def _retrieve_and_update(x: dict[str, Any]) -> dict[str, Allowed]:
    if x["is_existing_customer"] and x["ckycr_update_informed"]:
        return {
            "record_retrieved": exactly(True),
            "bank_record_updated": exactly(True),
        }
    # The text does not forbid retrieving or updating in other cases.
    return {}


def _probes() -> list[dict[str, Any]]:
    # Two yes/no inputs have only four combinations; the case where the duty
    # applies is repeated between its neighbours to reach the minimum of six.
    pairs = [
        (True, True),
        (True, False),
        (True, True),
        (False, True),
        (True, True),
        (False, False),
    ]
    return [
        {"is_existing_customer": existing, "ckycr_update_informed": informed}
        for existing, informed in pairs
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="ckycr-update-retrieval",
        record="65#16",
        cite="RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
             "paragraph 65(8), fourth sentence",
        effective="2025-11-28",
        inputs=(
            Var("is_existing_customer", "bool"),
            Var("ckycr_update_informed", "bool"),
        ),
        outputs=("record_retrieved", "bank_record_updated"),
        readings={
            "once informed of an update for an existing customer, the bank "
            "both retrieves the record and updates its own":
                _retrieve_and_update,
        },
        probes=_probes,
        source="primary",
    )
]
