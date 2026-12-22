from rulekit import Rule, Var, at_least


def every_available_channel(x):
    """Each channel available for reaching the cardholder must carry the notice."""
    if not x["terms_altered"]:
        return {}  # no change in terms, so nothing has to be notified
    return {"channels_notified": at_least(x["channels_available"])}


def probes():
    return [
        {"terms_altered": altered, "channels_available": channels}
        for altered in (True, False)
        for channels in (0, 1, 2, 3, 5)
    ]


def valid(x):
    return x["channels_available"] >= 0


VERSIONS: list[Rule] = [
    Rule(
        id="terms-change-channels",
        record="79#3",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 79"
        ),
        effective="2025-11-28",
        inputs=(
            Var("terms_altered", "bool"),
            Var("channels_available", "int"),
        ),
        outputs=("channels_notified",),
        readings={
            "notice goes through every channel available for reaching the cardholder": (
                every_available_channel
            ),
        },
        probes=probes,
        valid=valid,
        source="primary",
    )
]
