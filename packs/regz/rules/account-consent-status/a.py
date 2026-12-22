from rulekit import Allowed, Reading, Rule, Var, exactly

from datetime import date, timedelta
from itertools import product
from typing import Any, Optional

PLANS = ("open_end_not_home_secured", "open_end_home_secured", "not_open_end")
ELECTIONS = ("none", "consent", "revocation")
COVERED_PLAN = "open_end_not_home_secured"


def _status(
    x: dict[str, Any], count_second: bool, consent_after_cease_counts: bool
) -> Optional[bool]:
    """Whether consent is in effect; None where the order within a day decides."""
    if x["issuer_ceased_paying"] and not consent_after_cease_counts:
        return False
    events = []
    if x["first_last_election"] != "none":
        events.append((x["first_election_date"], x["first_last_election"]))
    if count_second and x["second_last_election"] != "none":
        events.append((x["second_election_date"], x["second_last_election"]))
    if x["issuer_ceased_paying"]:
        events.append((x["issuer_ceased_date"], "ceased"))
    if not events:
        return False  # nobody has consented
    last_day = max(day for day, _ in events)
    last_kinds = {kind for day, kind in events if day == last_day}
    if "consent" not in last_kinds:
        return False
    if last_kinds == {"consent"}:
        return True
    return None


def _reading(duration_covers_all_plans: bool, consent_after_cease_counts: bool) -> Reading:
    def reading(x: dict[str, Any]) -> dict[str, Allowed]:
        joint = x["jointly_liable"]
        if x["plan_type"] == COVERED_PLAN:
            # (f): either joint consumer's election is the account's.
            status = _status(x, joint, consent_after_cease_counts)
        elif duration_covers_all_plans:
            # (h) applies but (f) does not, so nothing says whether a joint
            # consumer's election counts: constrain only where it is immaterial.
            status = _status(x, False, consent_after_cease_counts)
            if joint and status != _status(x, True, consent_after_cease_counts):
                status = None
        else:
            status = None
        return {} if status is None else {"consent_in_effect": exactly(status)}

    return reading


def _probes() -> list[dict[str, Any]]:
    day = date(2027, 3, 1)
    probes = []
    for plan in PLANS:
        if plan == COVERED_PLAN:
            second_offsets: tuple = (-1, 0, 1)
            cease_offsets: tuple = (None, -2, -1, 0, 1, 2)
        else:
            second_offsets = (-1, 1)
            cease_offsets = (None, -2, 2)
        for joint, first, second, second_offset, cease_offset in product(
            (True, False), ELECTIONS, ELECTIONS, second_offsets, cease_offsets
        ):
            probes.append(
                {
                    "plan_type": plan,
                    "jointly_liable": joint,
                    "first_last_election": first,
                    "first_election_date": day,
                    "second_last_election": second,
                    "second_election_date": day + timedelta(days=second_offset),
                    "issuer_ceased_paying": cease_offset is not None,
                    "issuer_ceased_date": day + timedelta(days=cease_offset or 0),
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
            "duration rule (h) covers every plan type; "
            "a consent after the issuer ceased is effective": _reading(True, True),
            "duration rule (h) covers every plan type; "
            "no consent is effective once the issuer has ceased": _reading(True, False),
            "only open-end not home-secured plans are covered; "
            "a consent after the issuer ceased is effective": _reading(False, True),
            "only open-end not home-secured plans are covered; "
            "no consent is effective once the issuer has ceased": _reading(False, False),
        },
        probes=_probes,
        source="primary",
        notes=(
            "The latest event governs. Where a consent and a revocation or "
            "cessation share the latest day, their order is unknown and the "
            "output is left unconstrained."
        ),
    )
]
