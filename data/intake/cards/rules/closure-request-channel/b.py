from rulekit import Rule, Var, exactly

CHANNELS = (
    "helpline",
    "dedicated_email",
    "ivr",
    "website_link",
    "internet_banking",
    "mobile_app",
    "post",
    "other",
)
NAMED_IN_TEXT = CHANNELS[:6]


def named_channels_must_be_open(x):
    """The option must exist on each channel the text names; "any other mode"
    lets the issuer add more, without obliging it to."""
    if x["request_channel"] in NAMED_IN_TEXT:
        return {"request_accepted": exactly(True)}
    return {}


def every_mode_must_be_open(x):
    """ "Or any other mode" gives the cardholder the option of any mode at all."""
    return {"request_accepted": exactly(True)}


def probes():
    return [{"request_channel": channel} for channel in CHANNELS]


VERSIONS = [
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
            "named_channels_must_be_open": named_channels_must_be_open,
            "every_mode_must_be_open": every_mode_must_be_open,
        },
        probes=probes,
        source="primary",
        notes=(
            "'Such as' could also be taken as purely illustrative, so that any "
            "several channels would do. That is a condition on the whole set of "
            "channels offered, which one request's channel cannot show; it is "
            "recorded in gaps.json and not encoded, since as a reading it would "
            "constrain nothing here."
        ),
    )
]
