from rulekit import Rule, Var, exactly


def _retrieve_and_update_once_informed(x):
    if x["is_existing_customer"] and x["ckycr_update_informed"]:
        return {"record_retrieved": exactly(True), "bank_record_updated": exactly(True)}
    return {}  # the text neither requires nor forbids either step


def _probes():
    # Two yes/no inputs have only four combinations. The one that carries the
    # duty is repeated to reach the template's minimum of six probes.
    return [
        {"is_existing_customer": existing, "ckycr_update_informed": informed}
        for existing, informed in (
            (True, True),
            (True, False),
            (False, True),
            (False, False),
            (True, True),
            (True, True),
        )
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="ckycr-update-retrieval",
        record="65#16",
        cite=(
            "RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
            "paragraph 65(8), fourth sentence"
        ),
        effective="2025-11-28",
        inputs=(
            Var("is_existing_customer", "bool"),
            Var("ckycr_update_informed", "bool"),
        ),
        outputs=("record_retrieved", "bank_record_updated"),
        readings={
            "once informed of an update for an existing customer, the bank both "
            "retrieves the record and updates its own": _retrieve_and_update_once_informed,
        },
        probes=_probes,
        source="primary",
    )
]
