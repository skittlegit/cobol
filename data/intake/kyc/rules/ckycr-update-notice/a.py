from rulekit import Rule, Var, exactly

from itertools import product


def _every_reporting_entity_that_dealt_with_the_customer(x):
    if (
        x["ckycr_record_updated"]
        and x["is_reporting_entity"]
        and x["entity_dealt_with_customer"]
    ):
        return {"notice_mode": exactly("electronic")}
    return {}  # the text neither requires nor forbids a notice


def _probes():
    return [
        {
            "ckycr_record_updated": updated,
            "is_reporting_entity": reporting,
            "entity_dealt_with_customer": dealt,
        }
        for updated, reporting, dealt in product((True, False), repeat=3)
    ]


VERSIONS: list[Rule] = [
    Rule(
        id="ckycr-update-notice",
        record="65#15",
        cite=(
            "RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
            "paragraph 65(8), third sentence"
        ),
        effective="2025-11-28",
        inputs=(
            Var("ckycr_record_updated", "bool"),
            Var("is_reporting_entity", "bool"),
            Var("entity_dealt_with_customer", "bool"),
        ),
        outputs=("notice_mode",),
        readings={
            "every reporting entity that has dealt with the customer is informed "
            "electronically of an update": (
                _every_reporting_entity_that_dealt_with_the_customer
            ),
        },
        probes=_probes,
        source="primary",
    )
]
