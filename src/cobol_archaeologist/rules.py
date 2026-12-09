"""The rulebook: what each clause requires, computed, never asserted per finding.

A rule takes values for its inputs (in the regulation's terms, not the
program's) and says, for each reasonable reading of the clause, which outputs
are allowed. A rule constrains only what its clause requires or forbids: an
outcome more favourable to the customer than the clause demands (a larger
penalty paid, consent sought when not needed, an earlier review) is allowed. A program breaks a rule on an input only when its output is
outside what every reading allows. ``invariant_to`` lists inputs the clause
says an output must not depend on; that is checked with a pair of runs.

These are the rules for the A1 feasibility check, written directly. A2
rebuilds them from templates over the typed clause values, with versions and
structural tests.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any


@dataclass(frozen=True)
class Allowed:
    """A set of allowed values for one output, with a readable description."""

    test: Callable[[Any], bool]
    text: str

    def __call__(self, value: Any) -> bool:
        return self.test(value)


def exactly(expected: Any) -> Allowed:
    return Allowed(lambda value: value == expected, f"= {expected}")


def one_of(*allowed: Any) -> Allowed:
    return Allowed(lambda value: value in allowed, f"one of {list(allowed)}")


def at_least(floor: Any) -> Allowed:
    return Allowed(lambda value: value >= floor, f">= {floor}")


ANYTHING = Allowed(lambda value: True, "anything")


@dataclass(frozen=True)
class Var:
    name: str
    kind: str  # int, amount, pct, bool, enum, date
    values: tuple[str, ...] = ()  # for enum


Reading = Callable[[dict[str, Any]], dict[str, Allowed]]


@dataclass(frozen=True)
class Rule:
    id: str
    record: str  # clause record in data/regulations/clauses.jsonl
    cite: str
    effective: str  # date the version took effect
    inputs: tuple[Var, ...]
    outputs: tuple[str, ...]
    readings: dict[str, Reading]
    probes: Callable[[], list[dict[str, Any]]]  # inputs at the decision boundaries
    valid: Callable[[dict[str, Any]], bool] = lambda x: True
    invariant_to: tuple[str, ...] = ()
    marks: dict[str, tuple[Any, ...]] = field(default_factory=dict)  # thresholds

    def broken(self, x: dict[str, Any], y: dict[str, Any]) -> dict[str, dict[str, str]]:
        """For each reading the output breaks, what it required. Empty for a
        reading means that reading is satisfied; the rule is broken only if
        every reading appears."""
        broken: dict[str, dict[str, str]] = {}
        for name, reading in self.readings.items():
            required = reading(x)
            wrong = {
                out: allowed.text
                for out, allowed in required.items()
                if out in y and not allowed(y[out])
            }
            if wrong:
                broken[name] = wrong
        return broken

    def breaks_every_reading(self, x: dict[str, Any], y: dict[str, Any]) -> bool:
        return len(self.broken(x, y)) == len(self.readings)


def _d(value: str | int) -> Decimal:
    return Decimal(str(value))


def _around(values: Iterable[Decimal], step: Decimal) -> list[Decimal]:
    return sorted({v + d for v in values for d in (-step, 0, step) if v + d >= 0})


# ---------------------------------------------------------------- card rules

CC_2025 = "RBI (Commercial Banks - Credit Cards and Debit Cards) Directions, 2025"
KYC_2025 = "RBI (Commercial Banks - KYC) Directions, 2025"


def _closure_penalty_required(x: dict[str, Any]) -> dict[str, Allowed]:
    # 7 working days to close; Rs 500 per calendar day of delay after that.
    # From day counts alone the deadline's calendar day is unknown: it falls
    # between day 7 (no non-working days before it) and day 7 + all of them.
    # The least delay is therefore working days - 7, and the clause sets a
    # floor (the bank may pay more).
    working = x["elapsed_days"] - x["weekend_days"] - x["holiday_days"]
    if working <= 7:
        return {"penalty": ANYTHING}
    return {"penalty": at_least(500 * _d(working - 7))}


def _closure_penalty_probes() -> list[dict[str, Any]]:
    probes = []
    for off in (0, 1, 2, 4, 9):
        for elapsed in range(7 + off - 1, 7 + off + 3):
            for weekend, holiday in {(off, 0), (0, off), (off // 2, off - off // 2)}:
                probes.append(
                    {
                        "elapsed_days": elapsed,
                        "weekend_days": weekend,
                        "holiday_days": holiday,
                    }
                )
    return probes


CLOSURE_PENALTY = Rule(
    id="closure-penalty",
    record="CC-08a",
    cite=f"{CC_2025}, para 19",
    effective="2025-11-28",
    inputs=(
        Var("elapsed_days", "int"),
        Var("weekend_days", "int"),
        Var("holiday_days", "int"),
    ),
    outputs=("penalty",),
    readings={"calendar-day penalty": _closure_penalty_required},
    probes=_closure_penalty_probes,
    valid=lambda x: x["weekend_days"] + x["holiday_days"] <= x["elapsed_days"],
    marks={"elapsed_days": (7,)},
)


def _late_charge_required(x: dict[str, Any]) -> dict[str, Allowed]:
    # Penal charges only when more than three days past due, counted from
    # the payment due date, and only on the amount outstanding after it.
    if x["days_past_due"] <= 3 or x["outstanding"] == 0:
        return {"charge": exactly(_d(0))}
    return {"charge": ANYTHING}


LATE_CHARGE = Rule(
    id="late-charge",
    record="CC-09b-v",
    cite=f"{CC_2025}, para 23(5)",
    effective="2025-11-28",
    inputs=(
        Var("days_past_due", "int"),
        Var("outstanding", "amount"),
        Var("total_due", "amount"),
    ),
    outputs=("charge",),
    readings={"more than three days": _late_charge_required},
    probes=lambda: [
        {"days_past_due": dpd, "outstanding": out, "total_due": out + extra}
        for dpd in range(7)
        for out in (_d(0), _d("100.00"), _d("2500.50"))
        for extra in (_d(0), _d("1000.00"))
    ],
    valid=lambda x: x["outstanding"] <= x["total_due"],
    invariant_to=("total_due",),
    marks={"days_past_due": (3,)},
)


def _refund_cutoff_required(x: dict[str, Any]) -> dict[str, Allowed]:
    cutoff = min(x["credit_limit"] * _d("0.01"), _d(5000))
    if x["refund"] > cutoff:
        return {"consent_required": exactly(True)}
    return {"consent_required": ANYTHING}


def _refund_cutoff_probes() -> list[dict[str, Any]]:
    probes = []
    for limit in (
        "0",
        "1000",
        "99999.99",
        "100000",
        "499999.99",
        "500000",
        "500000.01",
        "1000000",
    ):
        cutoff = min(_d(limit) * _d("0.01"), _d(5000)).quantize(_d("0.01"))
        for refund in _around([cutoff], _d("0.01")):
            probes.append({"credit_limit": _d(limit), "refund": refund})
    return probes


REFUND_CUTOFF = Rule(
    id="refund-cutoff",
    record="CC-10h",
    cite=f"{CC_2025}, para 31",
    effective="2025-11-28",
    inputs=(Var("credit_limit", "amount"), Var("refund", "amount")),
    outputs=("consent_required",),
    readings={"beyond the lower cut-off": _refund_cutoff_required},
    probes=_refund_cutoff_probes,
    marks={"refund": (_d(5000),), "credit_limit": (_d(500000),)},
)


UNSOLICITED_PENALTY = Rule(
    id="unsolicited-penalty",
    record="CC-06a-iv",
    cite=f"{CC_2025}, para 11(4)",
    effective="2025-11-28",
    inputs=(Var("charges", "amount"),),
    outputs=("penalty",),
    readings={"twice the charges": lambda x: {"penalty": at_least(2 * x["charges"])}},
    probes=lambda: [
        {"charges": _d(v)} for v in ("0", "0.01", "1", "499.99", "1250.50")
    ],
)


def _over_limit_required(x: dict[str, Any]) -> dict[str, Allowed]:
    if x["projected_balance"] > x["credit_limit"] and not x["consent"]:
        return {"posted": exactly(False)}
    return {"posted": ANYTHING}


OVER_LIMIT = Rule(
    id="over-limit-consent",
    record="CC-06b-v",
    cite=f"{CC_2025}, para 12(5)",
    effective="2025-11-28",
    inputs=(
        Var("projected_balance", "amount"),
        Var("credit_limit", "amount"),
        Var("consent", "bool"),
    ),
    outputs=("posted",),
    readings={"never breached without consent": _over_limit_required},
    probes=lambda: [
        {"projected_balance": limit + d, "credit_limit": limit, "consent": consent}
        for limit in (_d(0), _d(1), _d(5000), _d(250000))
        for d in (_d(-1), _d(0), _d(1))
        if limit + d >= 0
        for consent in (False, True)
    ],
)


def _cic_update_required(x: dict[str, Any]) -> dict[str, Allowed]:
    if x["dispute_open"]:
        return {"action": exactly("hold")}
    if x["days_since_settlement"] > 30:
        return {"action": exactly("sla_breached")}
    return {"action": one_of("within_sla", "sla_breached")}


CIC_UPDATE = Rule(
    id="cic-update",
    record="CC-12b",
    cite=f"{CC_2025}, para 36",
    effective="2025-11-28",
    inputs=(Var("days_since_settlement", "int"), Var("dispute_open", "bool")),
    outputs=("action",),
    readings={"within 30 days of settlement": _cic_update_required},
    probes=lambda: [
        {"days_since_settlement": days, "dispute_open": dispute}
        for days in (0, 1, 29, 30, 31, 32, 60)
        for dispute in (False, True)
    ],
    marks={"days_since_settlement": (30,)},
)


def _grievance_readings() -> dict[str, Reading]:
    # "within a maximum period of 30 days from lodging": counting from the
    # day after lodging, eligibility starts on day 31; counting the lodging
    # day itself, on day 30.
    def reading(first_day: int) -> Reading:
        def required(x: dict[str, Any]) -> dict[str, Allowed]:
            days = (x["check_date"] - x["complaint_date"]).days
            return {"eligible": exactly(True) if days >= first_day else ANYTHING}

        return required

    return {"excluding lodging day": reading(31), "including lodging day": reading(30)}


def _grievance_probes() -> list[dict[str, Any]]:
    probes = []
    for year in (2026, 2027, 2028):
        for month in range(1, 13):
            for day in (1, 15, 28, 29, 30, 31):
                try:
                    lodged = dt.date(year, month, day)
                except ValueError:
                    continue
                for offset in (0, 28, 29, 30, 31, 32):
                    probes.append(
                        {
                            "complaint_date": lodged,
                            "check_date": lodged + dt.timedelta(days=offset),
                        }
                    )
    return probes


GRIEVANCE = Rule(
    id="grievance-ombudsman",
    record="CC-26c",
    cite=f"{CC_2025}, para 85",
    effective="2025-11-28",
    inputs=(Var("complaint_date", "date"), Var("check_date", "date")),
    outputs=("eligible",),
    readings=_grievance_readings(),
    probes=_grievance_probes,
    valid=lambda x: x["check_date"] >= x["complaint_date"],
)


# ----------------------------------------------------------------- KYC rules


def bo_partnership(effective: str) -> Rule:
    """Beneficial owner of a partnership firm: more than the threshold of
    capital or profits. 15% until the 2023-10-17 amendment, 10% after."""
    threshold = _d(15) if effective < "2023-10-17" else _d(10)
    cite = (
        "RBI KYC Master Direction 2016, sec 3(a)(iv)(b)"
        if effective < "2023-10-17"
        else f"{KYC_2025}, para 5(iv)(b)"
    )

    def required(x: dict[str, Any]) -> dict[str, Allowed]:
        owner = x["capital_pct"] > threshold or x["profit_pct"] > threshold
        return {"is_bo": exactly(True) if owner else ANYTHING}

    return Rule(
        id="bo-partnership",
        record="KYC-bo-threshold",
        cite=cite,
        effective=effective,
        inputs=(Var("capital_pct", "pct"), Var("profit_pct", "pct")),
        outputs=("is_bo",),
        readings={f"more than {threshold}%": required},
        probes=lambda: [
            {"capital_pct": a, "profit_pct": b}
            for a in _around([threshold], _d("0.01")) + [_d(0), _d(100)]
            for b in (_d(0), threshold, threshold + _d("0.01"))
        ],
        valid=lambda x: x["capital_pct"] <= 100 and x["profit_pct"] <= 100,
        marks={"capital_pct": (threshold,), "profit_pct": (threshold,)},
    )


BO_PARTNERSHIP = bo_partnership("2025-11-28")


def _kyc_periodic_readings() -> dict[str, Reading]:
    every = {"high": 2, "medium": 8, "low": 10}

    def due_at_mark(x: dict[str, Any]) -> dict[str, Allowed]:
        due = x["years_since_kyc"] >= every[x["risk"]]
        return {"due": exactly(True) if due else ANYTHING}

    def overdue_after_mark(x: dict[str, Any]) -> dict[str, Allowed]:
        due = x["years_since_kyc"] > every[x["risk"]]
        return {"due": exactly(True) if due else ANYTHING}

    return {"due at the mark": due_at_mark, "due after the mark": overdue_after_mark}


KYC_PERIODIC = Rule(
    id="kyc-periodic-updation",
    record="KYC-periodic-updation",
    cite=f"{KYC_2025}, para 42(1)",
    effective="2025-11-28",
    inputs=(
        Var("risk", "enum", ("high", "medium", "low")),
        Var("years_since_kyc", "int"),
    ),
    outputs=("due",),
    readings=_kyc_periodic_readings(),
    probes=lambda: [
        {"risk": risk, "years_since_kyc": years}
        for risk, mark in (("high", 2), ("medium", 8), ("low", 10))
        for years in range(max(0, mark - 2), mark + 3)
    ],
    marks={"years_since_kyc": (2, 8, 10)},
)


OVD_DOCUMENTS = (
    "passport",
    "driving-licence",
    "aadhaar-possession-proof",
    "voter-id-ECI",
    "nrega-job-card",
    "npr-letter",
)
OTHER_DOCUMENTS = ("pan-card", "ration-card", "utility-bill", "bank-statement")

OVD = Rule(
    id="ovd-list",
    record="KYC-ovd-list",
    cite=f"{KYC_2025}, para 5(xiv)",
    effective="2025-11-28",
    inputs=(Var("document", "enum", OVD_DOCUMENTS + OTHER_DOCUMENTS),),
    outputs=("accepted",),
    readings={
        "the six OVDs": lambda x: {"accepted": exactly(x["document"] in OVD_DOCUMENTS)}
    },
    probes=lambda: [{"document": doc} for doc in OVD_DOCUMENTS + OTHER_DOCUMENTS],
)


RULES = {
    rule.id: rule
    for rule in (
        CLOSURE_PENALTY,
        LATE_CHARGE,
        REFUND_CUTOFF,
        UNSOLICITED_PENALTY,
        OVER_LIMIT,
        CIC_UPDATE,
        GRIEVANCE,
        BO_PARTNERSHIP,
        KYC_PERIODIC,
        OVD,
    )
}


def rule(rule_id: str, effective: str | None = None) -> Rule:
    """A rule by id; ``effective`` picks an older version where one exists."""
    if rule_id == "bo-partnership" and effective is not None:
        return bo_partnership(effective)
    return RULES[rule_id]
