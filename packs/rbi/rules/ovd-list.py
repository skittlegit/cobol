"""ovd-list."""

from __future__ import annotations

from typing import Any

from common import ANCHOR, KYC_2016, KYC_2025
from rulekit import ANYTHING, Allowed, Rule, Var, exactly

OVD_DOCUMENTS = (
    "passport",
    "driving-licence",
    "aadhaar-possession-proof",
    "voter-id-ECI",
    "nrega-job-card",
    "npr-letter",
)


# Deemed OVDs for proof of address only, when the OVD lacks an updated
# address (proviso (b) to 5(xiv)). Whether a program may accept one depends
# on a purpose the rule does not see, so either answer is allowed.
DEEMED_DOCUMENTS = ("utility-bill",)


OTHER_DOCUMENTS = ("pan-card", "ration-card", "bank-statement")


def ovd_list(effective: str, cite: str, ovds: tuple[str, ...]) -> Rule:
    """5(xiv) (3(a)(xiv) before): the officially valid documents."""

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        doc = x["document"]
        if doc in ovds:
            return {"accepted": exactly(True)}
        if doc in OVD_DOCUMENTS or doc in DEEMED_DOCUMENTS:
            return {"accepted": ANYTHING}  # an OVD only later, or deemed one
        return {"accepted": exactly(False)}

    documents = OVD_DOCUMENTS + DEEMED_DOCUMENTS + OTHER_DOCUMENTS
    return Rule(
        id="ovd-list",
        record="KYC-ovd-list",
        cite=cite,
        effective=effective,
        inputs=(Var("document", "enum", documents),),
        outputs=("accepted",),
        readings={f"the {len(ovds)} OVDs": required},
        probes=lambda: [{"document": doc} for doc in documents],
    )


VERSIONS = [
    # Earliest pinned text (2018-07-12) lists five OVDs; proof of
    # possession of Aadhaar was inserted on 2019-05-29.
    ovd_list(
        "2018-07-12",
        f"{KYC_2016}, sec 3(a)(xiv)",
        tuple(d for d in OVD_DOCUMENTS if d != "aadhaar-possession-proof"),
    ),
    ovd_list(
        "2019-05-29",
        f"{KYC_2016} as amended 2019-05-29, sec 3(a)(xiv)",
        OVD_DOCUMENTS,
    ),
    ovd_list(ANCHOR, f"{KYC_2025}, para 5(xiv)", OVD_DOCUMENTS),
]
