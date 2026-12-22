from rulekit import Rule, Var, exactly

from datetime import date
from itertools import product

PLANS = ("open_end_not_home_secured", "open_end_home_secured", "not_open_end")
ELECTIONS = ("none", "consent", "revocation")


def _reading(consent_last_on_ties, cease_blocks_later_consent, duration_any_plan):
    def reading(x):
        second_counts = x["jointly_liable"]
        if x["plan_type"] != "open_end_not_home_secured":
            if not duration_any_plan:
                return {}
            # (f) does not cover this plan, so the text does not say what a joint
            # consumer's election does to the account; (h) covers the first's own.
            if x["jointly_liable"] and x["second_last_election"] != "none":
                return {}
            second_counts = False

        elections = [(x["first_last_election"], x["first_election_date"])]
        if second_counts:
            elections.append((x["second_last_election"], x["second_election_date"]))

        consents = [day for kind, day in elections if kind == "consent"]
        if not consents:
            return {"consent_in_effect": exactly(False)}
        given = max(consents)

        ends = [day for kind, day in elections if kind == "revocation"]
        if x["issuer_ceased_paying"]:
            if cease_blocks_later_consent:
                return {"consent_in_effect": exactly(False)}
            ends.append(x["issuer_ceased_date"])

        if consent_last_on_ties:
            in_effect = all(given >= day for day in ends)
        else:
            in_effect = all(given > day for day in ends)
        return {"consent_in_effect": exactly(in_effect)}

    return reading


_TIES = {
    "of events on one day the consent came last": True,
    "of events on one day the consent came first": False,
}
_CEASE = {
    "a decision to cease paying ends only consent given before it": False,
    "a decision to cease paying also keeps later consent from taking effect": True,
}
_SCOPE = {
    "the section covers only open-end plans not secured by a home": False,
    "paragraph (h) covers a consumer's own consent on any card account": True,
}


def _probes():
    before, day, after = date(2027, 3, 9), date(2027, 3, 10), date(2027, 3, 11)
    base = {
        "plan_type": "open_end_not_home_secured",
        "jointly_liable": True,
        "first_last_election": "none",
        "first_election_date": day,
        "second_last_election": "none",
        "second_election_date": day,
        "issuer_ceased_paying": False,
        "issuer_ceased_date": day,
    }
    probes = []
    # Every pair of elections, in each order, for each plan and liability.
    for plan, joint, first, second, second_day in product(
        PLANS, (True, False), ELECTIONS, ELECTIONS, (before, day, after)
    ):
        probes.append(
            {
                **base,
                "plan_type": plan,
                "jointly_liable": joint,
                "first_last_election": first,
                "second_last_election": second,
                "second_election_date": second_day,
            }
        )
    # A decision to cease paying before, on and after the day of consent.
    for plan, joint, (first, second), ceased_day in product(
        PLANS,
        (True, False),
        (("consent", "none"), ("none", "consent"), ("consent", "consent")),
        (before, day, after),
    ):
        probes.append(
            {
                **base,
                "plan_type": plan,
                "jointly_liable": joint,
                "first_last_election": first,
                "second_last_election": second,
                "issuer_ceased_paying": True,
                "issuer_ceased_date": ceased_day,
            }
        )
    # The other joint consumer consents again after the decision to cease.
    probes.append(
        {
            **base,
            "first_last_election": "consent",
            "first_election_date": before,
            "second_last_election": "consent",
            "second_election_date": after,
            "issuer_ceased_paying": True,
        }
    )
    return probes


VERSIONS: list[Rule] = [
    Rule(
        id="account-consent-status",
        record="1026.56(f)#1",
        cite="12 CFR 1026.56(f) and (h)",
        effective="2026-12-18",
        inputs=(
            Var("plan_type", "enum", PLANS),
            Var("jointly_liable", "bool"),
            Var("first_last_election", "enum", ELECTIONS),
            Var("first_election_date", "date"),
            Var("second_last_election", "enum", ELECTIONS),
            Var("second_election_date", "date"),
            Var("issuer_ceased_paying", "bool"),
            Var("issuer_ceased_date", "date"),
        ),
        outputs=("consent_in_effect",),
        readings={
            f"{tie}; {cease}; {scope}": _reading(
                _TIES[tie], _CEASE[cease], _SCOPE[scope]
            )
            for tie, cease, scope in product(_TIES, _CEASE, _SCOPE)
        },
        probes=_probes,
        source="primary",
        notes=(
            "Consent or revocation by either joint consumer counts for the account, "
            "so the latest event governs. Elections of a second consumer who is not "
            "jointly liable do not count."
        ),
    )
]
