from rulekit import Allowed, Rule, Var, one_of

from typing import Any


def _front_of_any_page(x: dict[str, Any]) -> dict[str, Allowed]:
    if x["statement_shows_fee"]:
        return {"notice_location": one_of("front_of_first_page", "front_of_later_page")}
    return {}  # the text asks nothing of a statement that shows no fee


def _probes() -> list[dict[str, Any]]:
    # Only two distinct inputs exist; they are repeated to give the six
    # probes the task asks for.
    return [{"statement_shows_fee": shows} for shows in (True, False)] * 3


VERSIONS: list[Rule] = [
    Rule(
        id="revocation-notice-placement",
        record="1026.56(d)(3)#1",
        cite="12 CFR 1026.56(d)(3)",
        effective="2026-12-18",
        inputs=(Var("statement_shows_fee", "bool"),),
        outputs=("notice_location",),
        readings={
            "front of whichever page of the statement the issuer chooses": _front_of_any_page,
        },
        probes=_probes,
        source="primary",
    )
]
