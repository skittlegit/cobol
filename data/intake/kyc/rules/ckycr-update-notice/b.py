from rulekit import Allowed, Rule, Var, exactly

from itertools import product
from typing import Any


def _electronic_notice(x: dict[str, Any]) -> dict[str, Allowed]:
    if (x["ckycr_record_updated"]
            and x["is_reporting_entity"]
            and x["entity_dealt_with_customer"]):
        return {"notice_mode": exactly("electronic")}
    # The text does not forbid informing anyone else.
    return {}


def _probes() -> list[dict[str, Any]]:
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
        cite="RBI (Commercial Banks - Know Your Customer) Directions, 2025, "
             "paragraph 65(8), third sentence",
        effective="2025-11-28",
        inputs=(
            Var("ckycr_record_updated", "bool"),
            Var("is_reporting_entity", "bool"),
            Var("entity_dealt_with_customer", "bool"),
        ),
        outputs=("notice_mode",),
        readings={
            "every reporting entity that has dealt with the customer is "
            "informed electronically of any update": _electronic_notice,
        },
        probes=_probes,
        source="primary",
    )
]
