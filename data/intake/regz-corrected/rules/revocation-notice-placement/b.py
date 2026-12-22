from rulekit import Rule, Var, one_of


def _front_of_any_one_page(x):
    if not x["statement_shows_fee"]:
        return {}
    return {"notice_location": one_of("front_of_first_page", "front_of_later_page")}


def _probes():
    # One yes/no input has only two cases; they are repeated to give six probes.
    return [{"statement_shows_fee": shows} for shows in (True, False) * 3]


VERSIONS: list[Rule] = [
    Rule(
        id="revocation-notice-placement",
        record="1026.56(d)(3)#1",
        cite="12 CFR 1026.56(d)(3)",
        effective="2026-12-18",
        inputs=(Var("statement_shows_fee", "bool"),),
        outputs=("notice_location",),
        readings={
            "the front of whichever page the issuer chooses": _front_of_any_one_page,
        },
        probes=_probes,
        source="primary",
    )
]
