"""The rule template. Each rule is a Rule; see TASK.md."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Allowed:
    """A set of allowed values for one output, with a readable description."""

    test: Callable[[Any], bool]
    text: str

    def __call__(self, value: Any) -> bool:
        try:
            return bool(self.test(value))
        except TypeError:  # printed text that is not a value of the right kind
            return False


def exactly(expected: Any) -> Allowed:
    return Allowed(lambda value: value == expected, f"= {expected}")


def one_of(*allowed: Any) -> Allowed:
    return Allowed(lambda value: value in allowed, f"one of {list(allowed)}")


def at_least(floor: Any) -> Allowed:
    return Allowed(lambda value: value >= floor, f">= {floor}")


def at_most(ceiling: Any) -> Allowed:
    return Allowed(lambda value: value <= ceiling, f"<= {ceiling}")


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
    record: str  # clause record in the pack's clauses.jsonl
    cite: str
    effective: str  # date the version took effect
    inputs: tuple[Var, ...]
    outputs: tuple[str, ...]
    readings: dict[str, Reading]
    probes: Callable[[], list[dict[str, Any]]]  # inputs at the decision boundaries
    valid: Callable[[dict[str, Any]], bool] = lambda x: True
    invariant_to: tuple[str, ...] = ()
    invariant_outputs: tuple[str, ...] = ()  # outputs the invariance covers; all if ()
    marks: dict[str, tuple[Any, ...]] = field(default_factory=dict)  # thresholds
    provisos: dict[str, str] = field(default_factory=dict)  # phrase -> input or why not
    omitted: tuple[str, ...] = ()  # limbs of the clause not encoded, with the reason
    source: str = "primary"  # or "secondary", "unapproved": no proven findings
    until: str | None = None  # last day in force; None while current
    notes: str = ""
    # What the classifier may move to find where an outcome flips (A19): an
    # input with numeric marks, or "start->end", two dates a period runs
    # between. Rules before A19 have none, so their classes do not change.
    edges: tuple[str, ...] = ()
    # The versions before this one, set when a pack chains them.
    earlier: tuple[Rule, ...] = field(default=(), repr=False, compare=False)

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

    def in_force(self, on: str) -> bool:
        return self.effective <= on and (self.until is None or on <= self.until)
