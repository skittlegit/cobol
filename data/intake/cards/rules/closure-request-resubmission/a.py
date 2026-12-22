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


def no_post_or_delaying_means(x):
    return {"means_insisted_on": one_of("none", "other_means_without_delay")}


def probes():
    return [{"request_channel": channel} for channel in CHANNELS]


VERSIONS: list[Rule] = [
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
            "post is itself a delaying means, barred with any other that delays": (
                no_post_or_delaying_means
            ),
        },
        probes=probes,
        source="primary",
        notes=(
            "'Post or any other means which may result in the delay' names post as "
            "one of the delaying means, so post is barred without proof of delay."
        ),
    )
]
