"""Proof: run inputs under GnuCOBOL, judge each run by the rule, report findings.

A finding is an input on which the program's output is outside what every
reading of the rule allows (an outcome break), or a pair of inputs differing
only in something the clause says the output must not depend on, with
different outputs (an invariance break).

Containment, so a finding means what it says:

- the input is data only: values encoded through the field's PICTURE;
- a run the program refuses (a ``rejects`` line of its binding) or that
  abends is not judged;
- the failing input is replayed three times in fresh directories and must
  give the same output;
- if the binding names the paragraph that decides the outputs, a traced run
  of the failing input must reach it, unless the run bypasses it: a previous
  version of the program is given, reaches that paragraph on the same input
  and does not break the rule there (the check this version skips is the
  drift);
- the failing input is run again under IBM's other truncation mode,
  TRUNC(BIN); a finding that does not survive it is marked dialect-sensitive;
- the finding records the build key: a hash of the compiler, flags, program
  and copybooks.

A finding is proven when its rule version rests on a primary source and the
paragraph check, if any, passed or found a bypass.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

from cobol_archaeologist import cobc
from cobol_archaeologist.bind import Binding, Interface, value_to_json
from cobol_archaeologist.bind import interface as make_interface
from cobol_archaeologist.packs import rule as get_rule
from cobol_archaeologist.rules import Rule

REPLAYS = 3
# IBM's TRUNC(BIN): binary fields hold what their bytes hold.
OTHER_DIALECT = ("-std=ibm",)
# Full-precision intermediates. ``-std=ibm`` truncates intermediate decimals
# as IBM does (arithmetic-osvs), but GnuCOBOL 3.2 gets some of those wrong:
# COMPUTE X = 500 * (D - 7) gives 0 into a PIC 9(9)V99 when D is 8. A
# finding must hold under both, or it is not proven (A7).
FULL_PRECISION = (*cobc.FLAGS, "-fno-arithmetic-osvs")
ARITHMETIC_TRIES = 200


@dataclass
class Observation:
    x: dict[str, Any]
    lines: list[str]
    outputs: dict[str, Any]
    abended: bool = False
    rejected: bool = False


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
    build: str = ""
    reached: bool | None = None  # governing paragraph reached; None if unnamed
    bypass: bool = False  # not reached, but the previous version reached it and held
    dialect: str | None = None  # under TRUNC(BIN): "breaks", "holds" or "no output"
    arithmetic: str | None = None  # the same, with full-precision intermediates

    @property
    def proven(self) -> bool:
        """Shown but not proven: a rule read only in a secondary source, a
        run that never reached the paragraph deciding the outputs (and is no
        bypass of it), or one that holds once intermediates keep their full
        precision."""
        return (
            self.source == "primary"
            and (self.reached is not False or self.bypass)
            and self.arithmetic != "holds"
        )

    def to_json(self) -> dict[str, Any]:
        return {
            "program": self.program,
            "rule": self.rule,
            "cite": self.cite,
            "effective": self.effective,
            "kind": self.kind,
            "source": self.source,
            "proven": self.proven,
            "reached": self.reached,
            "bypass": self.bypass,
            "dialect": self.dialect,
            "arithmetic": self.arithmetic,
            "inputs": _json(self.inputs),
            "lines": self.lines,
            "outputs": _json(self.outputs),
            "required": self.required,
            "neighbour": _json(self.neighbour),
            "failing_inputs": self.failing_inputs,
            "flags": list(self.flags),
            "build": self.build,
            "clock": self.clock,
        }


@dataclass
class Check:
    program: str
    rule: str
    runs: int = 0
    unrepresentable: int = 0
    abends: int = 0
    rejected: int = 0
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


def _distance(
    a: dict[str, Any],
    b: dict[str, Any],
    marked: set[str] | frozenset[str] = frozenset(),
) -> tuple[int, int, Decimal]:
    """How far apart two inputs are: how many values differ, how many of
    those are not thresholds of the rule (a neighbour across a threshold
    shows the boundary best), then by how much."""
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
    return len(differing), sum(k not in marked for k in differing), spread


def observe(
    build: cobc.Build,
    interface: Interface,
    rule: Rule,
    xs: list[dict[str, Any]],
    clock: str = cobc.DEFAULT_CLOCK,
) -> tuple[list[Observation], int]:
    """Run every input the program can represent; returns the observations
    and how many inputs it could not represent."""
    cache: dict[tuple[str, ...], tuple[dict[str, Any], bool, bool]] = {}
    observations: list[Observation] = []
    unrepresentable = 0
    for x in xs:
        full = interface.binding.complete(rule, x)
        if not rule.valid(full):
            continue
        try:
            lines = interface.lines(full)
        except ValueError:
            unrepresentable += 1
            continue
        key = tuple(lines)
        if key not in cache:
            seen = interface.execute(build, lines, clock)
            cache[key] = (seen.outputs, seen.abended, seen.rejected)
        outputs, abended, rejected = cache[key]
        observations.append(Observation(full, lines, outputs, abended, rejected))
    return observations, unrepresentable


@dataclass
class Target:
    """A compiled program with its binding, ready to run."""

    binding: Binding
    rule: Rule
    program: Path
    build: cobc.Build
    interface: Interface
    include: list[Path] = field(default_factory=list)
    modules: list[Path] = field(default_factory=list)  # called programs, linked in


def target(
    binding: Binding, program: Path | None = None, copybooks: list[Path] | None = None
) -> Target:
    """Compile the bound program (or ``program``, a variant with the same
    interface) and resolve its binding."""
    program = Path(program or binding.program)
    copybooks = copybooks or [binding.program.parent]
    source = program.read_text(encoding="utf-8", errors="replace")
    interface = make_interface(binding, source, copybooks)
    modules = cobc.callees(program, copybooks)
    build = interface.compile(program, copybooks, modules)
    if not build.ok:
        raise RuntimeError(f"{program.name} does not compile: {build.messages}")
    return Target(
        binding,
        get_rule(binding.rule, binding.effective, binding.pack),
        program,
        build,
        interface,
        copybooks,
        modules,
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


# ------------------------------------------------------------- containment


def _replays(t: Target, obs: Observation, clock: str) -> bool:
    for _ in range(REPLAYS):
        if t.interface.execute(t.build, obs.lines, clock).outputs != obs.outputs:
            return False
    return True


def _reached(t: Target, obs: Observation, clock: str) -> bool | None:
    """Whether a traced run of ``obs`` enters the binding's paragraph."""
    paragraph = t.binding.paragraph
    if not paragraph:
        return None
    traced = t.interface.compile(t.program, t.include, t.modules, trace=True)
    run = t.interface.execute(traced, obs.lines, clock).run
    return paragraph.upper() in {p.upper() for p in run.paragraphs()}


def _bypass(previous: Target, obs: Observation, clock: str) -> bool:
    """Whether the previous version, on the same input, reaches the
    paragraph and gives outputs that do not break the rule."""
    if _reached(previous, obs, clock) is not True:
        return False
    seen = previous.interface.execute(previous.build, obs.lines, clock)
    return (
        not seen.abended
        and not seen.rejected
        and bool(seen.outputs)
        and not previous.rule.broken(obs.x, seen.outputs)
    )


def _dialect(
    t: Target,
    obs: list[Observation],
    clock: str,
    flags: tuple[str, ...] = OTHER_DIALECT,
) -> str:
    """The same inputs under other ``flags`` (TRUNC(BIN) by default):
    "breaks" if the finding stands there too, "holds" if it does not, "no
    output" if nothing to judge."""
    other = t.interface.compile(t.program, t.include, t.modules, flags=flags)
    if not other.ok:
        return "no output"
    outputs = []
    for o in obs:
        seen = t.interface.execute(other, o.lines, clock)
        if seen.abended or seen.rejected:
            return "no output"
        outputs.append(seen.outputs)
    if not all(outputs):
        return "no output"
    if len(obs) == 1:
        return (
            "breaks" if t.rule.breaks_every_reading(obs[0].x, outputs[0]) else "holds"
        )
    watched = t.rule.invariant_outputs or t.rule.outputs
    a, b = ({k: v for k, v in out.items() if k in watched} for out in outputs)
    return "breaks" if a != b else "holds"


def judge(
    t: Target,
    observations: list[Observation],
    clock: str = cobc.DEFAULT_CLOCK,
    previous: Target | None = None,
) -> Check:
    """Findings from observations already made on ``t``; ``previous``, an
    earlier version of the same program, allows a bypass of the paragraph."""
    rule, build, binding = t.rule, t.build, t.binding
    result = Check(program=t.program.name, rule=rule.id)
    result.observations = observations
    result.runs = len({tuple(o.lines) for o in observations})
    result.abends = sum(o.abended for o in observations)
    result.rejected = sum(o.rejected and not o.abended for o in observations)
    judged = [o for o in observations if not o.abended and not o.rejected and o.outputs]
    program = t.program
    marked = set(rule.marks)

    def finding(kind: str, worst: Observation, **extra: Any) -> Finding:
        reached = _reached(t, worst, clock)
        return Finding(
            program=program.name,
            rule=rule.id,
            cite=rule.cite,
            effective=rule.effective,
            kind=kind,
            source=rule.source,
            inputs=worst.x,
            lines=worst.lines,
            outputs=worst.outputs,
            flags=build.flags,
            clock=clock,
            build=build.key,
            reached=reached,
            bypass=reached is False
            and previous is not None
            and _bypass(previous, worst, clock),
            **extra,
        )

    failing = [o for o in judged if rule.breaks_every_reading(o.x, o.outputs)]
    passing = [o for o in judged if not rule.broken(o.x, o.outputs)]
    if failing:
        # The smallest failing input that also fails with full-precision
        # intermediates; the smallest one if none of the first few does.
        ordered = sorted(failing, key=lambda o: _size(o.x))
        arithmetic = {}
        for o in ordered[:ARITHMETIC_TRIES]:
            arithmetic[id(o)] = _dialect(t, [o], clock, FULL_PRECISION)
            if arithmetic[id(o)] != "holds":
                worst = o
                break
        else:
            worst = ordered[0]
        if _replays(t, worst, clock):
            near = min(
                passing, key=lambda o: _distance(worst.x, o.x, marked), default=None
            )
            result.findings.append(
                finding(
                    "outcome",
                    worst,
                    required=rule.broken(worst.x, worst.outputs),
                    neighbour=(
                        {"inputs": near.x, "outputs": near.outputs} if near else None
                    ),
                    failing_inputs=len(failing),
                    dialect=_dialect(t, [worst], clock),
                    arithmetic=arithmetic[id(worst)],
                )
            )
        else:
            result.unreproducible += 1

    bound = binding.bound_inputs()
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
        if _replays(t, a, clock) and _replays(t, b, clock):
            result.findings.append(
                finding(
                    "invariance",
                    a,
                    required={
                        "all": {
                            o: f"must not depend on {var}"
                            for o in watched
                            if o in a.outputs
                        }
                    },
                    neighbour={"inputs": b.x, "outputs": b.outputs},
                    failing_inputs=len(pairs),
                    dialect=_dialect(t, [a, b], clock),
                    arithmetic=_dialect(t, [a, b], clock, FULL_PRECISION),
                )
            )
        else:
            result.unreproducible += 1
    return result
