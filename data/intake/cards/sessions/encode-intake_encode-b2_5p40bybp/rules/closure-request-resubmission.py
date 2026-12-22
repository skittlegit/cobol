from rulekit import Rule, Var, one_of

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


def no_insistence_on_post_or_delaying_means(x):
    """Post is named outright ("post or any other means which may ..." treats it
    as one of the delaying means); other means are barred only if they may delay
    receipt. The bar holds whatever channel was used first."""
    return {"means_insisted_on": one_of("none", "other_means_without_delay")}


def probes():
    return [{"request_channel": channel} for channel in CHANNELS]


VERSIONS = [
    Rule(
        id="closure-request-resubmission",
        record="19#4",
        cite=(
            "RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and "
            "Conduct) Directions, 2025, paragraph 19"
        ),
        effective="2025-11-28",
        inputs=(Var("request_channel", "enum", CHANNELS),),
        outputs=("means_insisted_on",),
        readings={
            "no_insistence_on_post_or_delaying_means": (
                no_insistence_on_post_or_delaying_means
            ),
        },
        probes=probes,
        source="primary",
    )
]
