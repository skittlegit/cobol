from rulekit import Rule, Var, exactly

NAMED = (
    "helpline",
    "dedicated_email",
    "ivr",
    "website_link",
    "internet_banking",
    "mobile_app",
)
CHANNELS = NAMED + ("post", "other")


def named_channels_required(x):
    if x["request_channel"] in NAMED:
        return {"request_accepted": exactly(True)}
    return {}


def every_mode_required(x):
    return {"request_accepted": exactly(True)}


def named_channels_are_examples(x):
    # The duty is to offer several channels. Refusing one of them does not show
    # that several others were not on offer.
    return {}


def probes():
    return [{"request_channel": channel} for channel in CHANNELS]


VERSIONS: list[Rule] = [
    Rule(
        id="closure-request-channel",
        record="19#3",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 19"
        ),
        effective="2025-11-28",
        inputs=(Var("request_channel", "enum", CHANNELS),),
        outputs=("request_accepted",),
        readings={
            "each channel named in the text must be open": named_channels_required,
            "'or any other mode' opens every channel": every_mode_required,
            "'such as' gives examples; several channels are due, no particular one": (
                named_channels_are_examples
            ),
        },
        probes=probes,
        source="primary",
        notes=(
            "Under the third reading one refused channel is never a breach by "
            "itself: the interface does not say which other channels are offered."
        ),
    )
]
