"""Proof: run inputs under GnuCOBOL, judge each run by the rule, report findings.

A finding is an input on which the program's output is outside what every
reading of the rule allows (an outcome break), or a pair of inputs differing
only in something the clause says the output must not depend on, with
different outputs (an invariance break). Each finding carries its smallest
failing input, the nearest input that passes, and a replay: the failing input
is run three more times in fresh directories and must give the same output.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

from cobol_archaeologist import cobc
from cobol_archaeologist.bind import Binding, Interface, value_to_json
from cobol_archaeologist.rules import Rule
from cobol_archaeologist.rules import rule as get_rule

REPLAYS = 3


@dataclass
class Observation:
    x: dict[str, Any]
    lines: list[str]
    outputs: dict[str, Any]
    abended: bool = False


@dataclass
class Finding:
    program: str
    rule: str
    cite: str
    effective: str
    kind: str  # outcome or invariance
    source: str  # primary, or secondary: reported but not proven
    inputs: dict[str, Any]
    lines: list[str]
    outputs: dict[str, Any]
    required: dict[str, dict[str, str]]
    neighbour: dict[str, Any] | None
    failing_inputs: int
    flags: tuple[str, ...]
    clock: str

    @property
    def proven(self) -> bool:
        """A finding against a rule read only in a secondary source is shown
        but not counted as proven."""
        return self.source == "primary"

    def to_json(self) -> dict[str, Any]:
        return {
            "program": self.program,
            "rule": self.rule,
            "cite": self.cite,
            "effective": self.effective,
            "kind": self.kind,
            "source": self.source,
            "proven": self.proven,
            "inputs": _json(self.inputs),
            "lines": self.lines,
            "outputs": _json(self.outputs),
            "required": self.required,
            "neighbour": _json(self.neighbour),
            "failing_inputs": self.failing_inputs,
            "flags": list(self.flags),
            "clock": self.clock,
        }


@dataclass
class Check:
    program: str
    rule: str
    runs: int = 0
    unrepresentable: int = 0
    abends: int = 0
    unreproducible: int = 0
    findings: list[Finding] = field(default_factory=list)
    observations: list[Observation] = field(default_factory=list)


def _json(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _json(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_json(v) for v in value]
    return value_to_json(value)


def _seen(o: Observation, outputs: tuple[str, ...]) -> dict[str, Any]:
    return {k: v for k, v in o.outputs.items() if k in outputs}


def _size(x: dict[str, Any]) -> Decimal:
    total = Decimal(0)
    for value in x.values():
        if isinstance(value, bool):
            total += int(value)
        elif isinstance(value, (int, Decimal)):
            total += abs(Decimal(value))
        elif isinstance(value, dt.date):
            total += value.toordinal() - 738000
    return total


def _distance(a: dict[str, Any], b: dict[str, Any]) -> tuple[int, Decimal]:
    differing = [k for k in a if a[k] != b.get(k)]
    spread = Decimal(0)
    for k in differing:
        x, y = a[k], b.get(k)
        if isinstance(x, dt.date) and isinstance(y, dt.date):
            spread += abs((x - y).days)
        elif isinstance(x, (int, Decimal)) and isinstance(y, (int, Decimal)):
            spread += abs(Decimal(x) - Decimal(y))
        else:
            spread += 1
    return len(differing), spread


def observe(
    build: cobc.Build,
    interface: Interface,
    rule: Rule,
    xs: list[dict[str, Any]],
    clock: str = cobc.DEFAULT_CLOCK,
) -> tuple[list[Observation], int]:
    """Run every input the program can represent; returns the observations
    and how many inputs it could not represent."""
    cache: dict[tuple[str, ...], tuple[dict[str, Any], bool]] = {}
    observations: list[Observation] = []
    unrepresentable = 0
    assumed = interface.binding.assumed(rule)
    for x in xs:
        full = {**x, **assumed}
        if not rule.valid(full):
            continue
        try:
            lines = interface.lines(full)
        except ValueError:
            unrepresentable += 1
            continue
        key = tuple(lines)
        if key not in cache:
            run = cobc.run(build, lines=lines, clock=clock)
            abended = run.timed_out or run.exit_code != 0
            cache[key] = (interface.outputs(run.stdout), abended)
        outputs, abended = cache[key]
        observations.append(Observation(full, lines, outputs, abended))
    return observations, unrepresentable


def _replays(
    build: cobc.Build, interface: Interface, obs: Observation, clock: str
) -> bool:
    for _ in range(REPLAYS):
        run = cobc.run(build, lines=obs.lines, clock=clock)
        if interface.outputs(run.stdout) != obs.outputs:
            return False
    return True


@dataclass
class Target:
    """A compiled program with its binding, ready to run."""

    binding: Binding
    rule: Rule
    program: Path
    build: cobc.Build
    interface: Interface


def target(
    binding: Binding, program: Path | None = None, copybooks: list[Path] | None = None
) -> Target:
    """Compile the bound program (or ``program``, a variant with the same
    interface) and resolve its binding."""
    program = Path(program or binding.program)
    copybooks = copybooks or [binding.program.parent]
    source = program.read_text(encoding="utf-8", errors="replace")
    interface = Interface(binding, source, copybooks)
    build = cobc.compile_program(program, include=copybooks)
    if not build.ok:
        raise RuntimeError(f"{program.name} does not compile: {build.messages}")
    return Target(
        binding, get_rule(binding.rule, binding.effective), program, build, interface
    )


def check(
    binding: Binding,
    xs: list[dict[str, Any]],
    program: Path | None = None,
    copybooks: list[Path] | None = None,
    clock: str = cobc.DEFAULT_CLOCK,
) -> Check:
    """Run ``xs`` on the bound program (or on ``program``, a variant with the
    same interface) and report findings against the binding's rule."""
    t = target(binding, program, copybooks)
    observations, unrepresentable = observe(t.build, t.interface, t.rule, xs, clock)
    result = judge(t, observations, clock)
    result.unrepresentable = unrepresentable
    return result


def judge(
    t: Target, observations: list[Observation], clock: str = cobc.DEFAULT_CLOCK
) -> Check:
    """Findings from observations already made on ``t``."""
    rule, build, interface, binding = t.rule, t.build, t.interface, t.binding
    result = Check(program=t.program.name, rule=rule.id)
    result.observations = observations
    result.runs = len({tuple(o.lines) for o in observations})
    result.abends = sum(o.abended for o in observations)
    judged = [o for o in observations if not o.abended and o.outputs]
    program = t.program

    failing = [o for o in judged if rule.breaks_every_reading(o.x, o.outputs)]
    passing = [o for o in judged if not rule.broken(o.x, o.outputs)]
    if failing:
        worst = min(failing, key=lambda o: _size(o.x))
        if _replays(build, interface, worst, clock):
            near = min(passing, key=lambda o: _distance(worst.x, o.x), default=None)
            result.findings.append(
                Finding(
                    program=program.name,
                    rule=rule.id,
                    cite=rule.cite,
                    effective=rule.effective,
                    kind="outcome",
                    source=rule.source,
                    inputs=worst.x,
                    lines=worst.lines,
                    outputs=worst.outputs,
                    required=rule.broken(worst.x, worst.outputs),
                    neighbour=(
                        {"inputs": near.x, "outputs": near.outputs} if near else None
                    ),
                    failing_inputs=len(failing),
                    flags=build.flags,
                    clock=clock,
                )
            )
        else:
            result.unreproducible += 1

    bound = {line.get("input") for line in binding.accept}
    watched = rule.invariant_outputs or rule.outputs
    for var in rule.invariant_to:
        if var not in bound:
            continue
        groups: dict[tuple, list[Observation]] = {}
        for o in judged:
            key = tuple(sorted((k, str(v)) for k, v in o.x.items() if k != var))
            groups.setdefault(key, []).append(o)
        pairs = [
            (a, b)
            for group in groups.values()
            for a in group
            for b in group
            if a.x[var] < b.x[var] and _seen(a, watched) != _seen(b, watched)
        ]
        if not pairs:
            continue
        a, b = min(pairs, key=lambda p: _size(p[0].x) + _size(p[1].x))
        if _replays(build, interface, a, clock) and _replays(
            build, interface, b, clock
        ):
            result.findings.append(
                Finding(
                    program=program.name,
                    rule=rule.id,
                    cite=rule.cite,
                    effective=rule.effective,
                    kind="invariance",
                    source=rule.source,
                    inputs=a.x,
                    lines=a.lines,
                    outputs=a.outputs,
                    required={
                        "all": {
                            o: f"must not depend on {var}"
                            for o in watched
                            if o in a.outputs
                        }
                    },
                    neighbour={"inputs": b.x, "outputs": b.outputs},
                    failing_inputs=len(pairs),
                    flags=build.flags,
                    clock=clock,
                )
            )
        else:
            result.unreproducible += 1
    return result
