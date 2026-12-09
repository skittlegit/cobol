"""RBI KYC rules encoded from the texts in sources/. See NOTES.md."""

from __future__ import annotations

from decimal import Decimal
from itertools import product
from typing import Any

from rulekit import ANYTHING, Allowed, Rule, Var, exactly

D = Decimal

# ---------------------------------------------------------------------------
# bo-partnership  (record KYC-bo-threshold)
# ---------------------------------------------------------------------------

BO_INPUTS = (Var("capital_pct", "pct"), Var("profit_pct", "pct"))
BO_OUTPUTS = ("is_bo",)


def _bo_valid(x: dict[str, Any]) -> bool:
    return all(D(0) <= x[k] <= D(100) for k in ("capital_pct", "profit_pct"))


_BO_POINTS = [D("0"), D("9.99"), D("10"), D("10.01"), D("14.99"), D("15"),
              D("15.01"), D("50"), D("100")]


def _bo_probes() -> list[dict[str, Any]]:
    return [{"capital_pct": c, "profit_pct": p} for c, p in product(_BO_POINTS, _BO_POINTS)]


def _bo_reading(threshold: Decimal):
    def reading(x: dict[str, Any]) -> dict[str, Allowed]:
        # "more than N per cent of capital or profits": strictly above the
        # threshold on either measure makes the person a beneficial owner.
        if x["capital_pct"] > threshold or x["profit_pct"] > threshold:
            return {"is_bo": exactly(True)}
        # At or below the threshold the text does not forbid identifying the
        # person (from 2023 they may be a BO through "control through other
        # means", which has no input); over-identification is stricter.
        return {"is_bo": ANYTHING}
    return reading


BO_2018 = Rule(
    id="bo-partnership",
    record="KYC-bo-threshold",
    cite="KYC Master Direction 2016 as consolidated through 2018-07-12 (kyc2018), para 3(a)(iv)(b)",
    effective="2018-07-12",
    until="2023-10-16",
    inputs=BO_INPUTS,
    outputs=BO_OUTPUTS,
    readings={"more-than-15-capital-or-profits": _bo_reading(D("15"))},
    probes=_bo_probes,
    valid=_bo_valid,
    marks={"capital_pct": (D("15"),), "profit_pct": (D("15"),)},
    provisos={
        "whether acting alone or together, or through one or more juridical person":
            "no input; capital_pct/profit_pct taken as the person's aggregate holding, direct and indirect",
        "Where no natural person is identified ... senior managing official":
            "no input for the person's position; below-threshold output left unconstrained",
    },
    omitted=(
        "Explanation (senior managing official as BO where no natural person is identified): no input for position held",
    ),
    notes="Strict 'more than': exactly 15% is not above the threshold. Either measure suffices.",
)

BO_2023 = Rule(
    id="bo-partnership",
    record="KYC-bo-threshold",
    cite=("RBI circular DOR.AML.REC.44/14.01.001/2023-24 of 2023-10-17 (kyc2023), Annex item II; "
          "text as in KYC MD updated 2025-08-14 (kyc2025c) para 3(a)(iv)(b), footnote 8; "
          "carried unchanged into RBI (Commercial Banks - KYC) Directions, 2025 (kyc2025), sub-clause (b)"),
    effective="2023-10-17",
    inputs=BO_INPUTS,
    outputs=BO_OUTPUTS,
    readings={"more-than-10-capital-or-profits": _bo_reading(D("10"))},
    probes=_bo_probes,
    valid=_bo_valid,
    marks={"capital_pct": (D("10"),), "profit_pct": (D("10"),)},
    provisos={
        "or who exercises control through other means":
            "no input for control; a person at or below 10% may still be a BO, so is_bo is unconstrained there",
        "Explanation: 'control' shall include the right to control the management or policy decision":
            "no input",
        "whether acting alone or together, or through one or more juridical person(s)":
            "no input; pct inputs taken as the person's aggregate holding, direct and indirect",
    },
    omitted=(
        "Control-through-other-means limb: no input, so it can only widen who is a BO and is left unconstrained",
    ),
    notes="Threshold lowered from 15% to 10% and control limb added. kyc2025 (2025-11-28) repeats the text, so no new version.",
)

# ---------------------------------------------------------------------------
# ovd-list  (record KYC-ovd-list)
# ---------------------------------------------------------------------------

OVD_VALUES = (
    "passport",
    "driving-licence",
    "aadhaar-possession-proof",
    "voter-id-ECI",
    "nrega-job-card",
    "npr-letter",
    "utility-bill",
    "pan-card",
    "ration-card",
    "bank-statement",
)
OVD_INPUTS = (Var("document", "enum", OVD_VALUES),)
OVD_OUTPUTS = ("accepted",)

OVD_2018_LIST = frozenset({"passport", "driving-licence", "voter-id-ECI", "nrega-job-card", "npr-letter"})
OVD_2019_LIST = OVD_2018_LIST | {"aadhaar-possession-proof"}


def _ovd_probes() -> list[dict[str, Any]]:
    return [{"document": d} for d in OVD_VALUES]


def _ovd_reading(listed: frozenset[str], deemed: frozenset[str] = frozenset()):
    def reading(x: dict[str, Any]) -> dict[str, Allowed]:
        doc = x["document"]
        if doc in listed:
            return {"accepted": exactly(True)}
        if doc in deemed:
            # Deemed OVD only where the customer's OVD lacks an updated
            # address (no input): acceptance is neither required nor forbidden.
            return {"accepted": ANYTHING}
        return {"accepted": exactly(False)}
    return reading


OVD_2018 = Rule(
    id="ovd-list",
    record="KYC-ovd-list",
    cite="KYC Master Direction 2016 as consolidated through 2018-07-12 (kyc2018), para 3(a)(xiv)",
    effective="2018-07-12",
    until="2019-05-28",
    inputs=OVD_INPUTS,
    outputs=OVD_OUTPUTS,
    readings={"closed-list": _ovd_reading(OVD_2018_LIST)},
    probes=_ovd_probes,
    provisos={
        "Explanation 1 (change of name supported by marriage certificate or Gazette notification)":
            "no input; affects whether a listed document with a changed name is still an OVD",
    },
    omitted=("Explanation 1 on change of name: no input",),
    notes="Five documents only; no Aadhaar and no deemed-OVD proviso in this text.",
)

OVD_2019 = Rule(
    id="ovd-list",
    record="KYC-ovd-list",
    cite=("KYC MD updated 2025-08-14 (kyc2025c) para 3(a)(xiv), footnote 17: proof of possession of "
          "Aadhaar number inserted vide DBR.AML.BC.No.39/14.01.001/2018-19 dated 2019-05-29"),
    effective="2019-05-29",
    until="2020-01-08",
    inputs=OVD_INPUTS,
    outputs=OVD_OUTPUTS,
    readings={"closed-list": _ovd_reading(OVD_2019_LIST)},
    probes=_ovd_probes,
    provisos={
        "proviso (a): Aadhaar proof submitted in such form as issued by UIDAI":
            "no input for the form of the Aadhaar proof",
        "Explanation (change of name)": "no input",
    },
    omitted=(
        "Deemed-OVD proviso (b): its footnote dates it 2020-01-09 ('Amended'); its earlier form is not in the files",
        "Explanation on change of name: no input",
    ),
)

OVD_2020 = Rule(
    id="ovd-list",
    record="KYC-ovd-list",
    cite=("KYC MD updated 2025-08-14 (kyc2025c) para 3(a)(xiv) with proviso (b), footnote 18 "
          "(DOR.AML.BC.No.27/14.01.001/2019-20 dated 2020-01-09); carried unchanged into "
          "RBI (Commercial Banks - KYC) Directions, 2025 (kyc2025), para (xiv) and provisos (a)-(d)"),
    effective="2020-01-09",
    inputs=OVD_INPUTS,
    outputs=OVD_OUTPUTS,
    readings={
        # The document is offered as proof of identity AND address; a utility
        # bill is deemed an OVD only "for the limited purpose of proof of
        # address", so it cannot be accepted as an OVD for this purpose.
        "utility-bill-not-ovd-for-identity": _ovd_reading(OVD_2019_LIST),
        # A utility bill is a deemed OVD; whether it may be accepted depends on
        # whether the customer's OVD lacks an updated address (no input).
        "utility-bill-deemed-ovd": _ovd_reading(OVD_2019_LIST, frozenset({"utility-bill"})),
    },
    probes=_ovd_probes,
    provisos={
        "proviso (a): Aadhaar proof submitted in such form as issued by UIDAI":
            "no input for the form of the Aadhaar proof",
        "proviso (b): where the OVD furnished by the customer does not have updated address":
            "no input; utility-bill left unconstrained under the deemed-OVD reading",
        "proviso (b): for the limited purpose of proof of address":
            "no input for purpose; input meaning says the document is offered for identity and address",
        "proviso (c): submit OVD with current address within three months": "no input",
        "proviso (d): foreign national's address documents": "no input; no enum value for such documents",
        "Explanation (change of name)": "no input",
    },
    omitted=(
        "Proviso (c) three-month follow-up and proviso (d) foreign-national documents: no inputs",
        "Other deemed documents (tax receipt, PPO, allotment letter): not among the enum values",
    ),
    notes="kyc2025 (2025-11-28) repeats the list and provisos without change in substance, so no new version.",
)

VERSIONS: dict[str, list[Rule]] = {
    "bo-partnership": [BO_2018, BO_2023],
    "ovd-list": [OVD_2018, OVD_2019, OVD_2020],
}
