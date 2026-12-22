"""card-activation."""

from __future__ import annotations

from typing import Any

from common import ANCHOR, CC_2022, CC_2022_FROM, CC_2025
from rulekit import (
    Allowed,
    Rule,
    Var,
    at_most,
    by_counting,
    dec,
    exactly,
    ints_around,
    passed,
)


def card_activation(effective: str, cite: str) -> Rule:
    """11(6): a card not activated for more than 30 days from issue needs
    OTP consent; with none, close it at no cost within seven working days of
    seeking it, subject to dues for a renewed or replaced card."""

    def required(x: dict[str, Any], c: str) -> dict[str, Allowed]:
        out: dict[str, Allowed] = {}
        if x["activated"]:
            return out
        if not x["consent_sought"] and passed(x["days_since_issue"], 30, c):
            out["seek_consent"] = exactly(True)
        if x["consent_sought"] and not x["consent"]:
            # The closure this clause orders is "without any cost", whenever
            # it happens; a credit to the cardholder is no cost (A3).
            out["closure_charge"] = at_most(dec(0))
            if passed(x["working_days_since_sought"], 7, c) and not (
                x["renewed"] and x["dues"] > 0
            ):
                out["close"] = exactly(True)
        return out

    def probes() -> list[dict[str, Any]]:
        return [
            {
                "days_since_issue": days,
                "activated": activated,
                "consent_sought": sought,
                "consent": consent,
                "working_days_since_sought": wd,
                "renewed": renewed,
                "dues": dues,
            }
            for activated in (False, True)
            for sought, consent in ((False, False), (True, False), (True, True))
            for wd in (ints_around(7) if sought else [0])
            for days in (sorted({30 + wd, 31 + wd, 60}) if sought else ints_around(30))
            for renewed, dues in (
                (False, dec(0)),
                (True, dec(0)),
                (True, dec("120.00")),
            )
        ]

    return Rule(
        id="card-activation",
        record="CC-06a-vi",
        cite=cite,
        effective=effective,
        inputs=(
            Var("days_since_issue", "int"),
            Var("activated", "bool"),
            Var("consent_sought", "bool"),
            Var("consent", "bool"),
            Var("working_days_since_sought", "int"),
            Var("renewed", "bool"),
            Var("dues", "amount"),
        ),
        outputs=("seek_consent", "close", "closure_charge"),
        readings=by_counting(required),
        probes=probes,
        # Consent is sought only once 30 days have passed, and the working
        # days since then are at most the calendar days (A7: ACTIVAT1 was
        # judged on a card asked for consent on the day it was issued).
        valid=lambda x: (
            (x["consent_sought"] or not x["consent"])
            and (x["consent_sought"] or x["working_days_since_sought"] == 0)
            and (
                not x["consent_sought"]
                or x["days_since_issue"] >= 30 + x["working_days_since_sought"]
            )
        ),
        marks={"days_since_issue": (30,), "working_days_since_sought": (7,)},
        provisos={"absent consent": "consent", "without cost": "output closure_charge"},
        omitted=(
            "the consent must be sought by OTP: the channel is not visible in a run",
        ),
    )


VERSIONS = [
    card_activation(CC_2022_FROM, f"{CC_2022}, para 6(a)(vi)"),
    card_activation(ANCHOR, f"{CC_2025}, para 11(6)"),
]
