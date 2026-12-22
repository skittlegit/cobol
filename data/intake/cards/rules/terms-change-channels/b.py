from rulekit import Rule, Var, at_least


def _every_available_channel(x):
    # Nothing is required when the terms have not been altered.
    if not x["terms_altered"]:
        return {}
    return {"channels_notified": at_least(x["channels_available"])}


def _valid(x):
    return x["channels_available"] >= 0


def _probes():
    return [
        {"terms_altered": altered, "channels_available": channels}
        for altered in (True, False)
        for channels in (0, 1, 2, 3, 5)
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="terms-change-channels",
        record="79#3",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance "
            "and Conduct) Directions, 2025, paragraph 79"
        ),
        effective="2025-11-28",
        inputs=(
            Var("terms_altered", "bool"),
            Var("channels_available", "int"),
        ),
        outputs=("channels_notified",),
        readings={
            "a change must be notified through every channel available for "
            "reaching the cardholder": _every_available_channel,
        },
        probes=_probes,
        valid=_valid,
        source="primary",
    )
]
