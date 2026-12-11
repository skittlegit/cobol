"""A7: bind, sweep, prove and classify every bound seed and temporal program.

Each binding in ``data/bindings`` is run on the program of the same name in
``data/programs/seed`` or ``data/programs/temporal`` (the A1 bindings of
GRVAGE1 and BOIDENT1 name A1's conformant bases; here they meet the seed
programs themselves). Inputs come from the mechanical sweep; Claude's inputs
are A8. For each program the result lists:

- proven findings: runs that break every reading of the rule in force,
  replayed, with the nearest passing run, and a drift class worked out from
  the evidence (:func:`classify`);
- runs that break some readings but not every one: "depends on reading",
  never a finding.

Programs not bound, and why, are in ``data/bindings/unbound.json``.

Writes ``data/detect/results.json`` and ``results.md``.

    python -m cobol_archaeologist.detect [PROGRAM ...]
"""

from __future__ import annotations

import datetime as dt
import json
import sys
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any

from cobol_archaeologist import prove, rules, sweep
from cobol_archaeologist.bind import Binding, value_to_json
from cobol_archaeologist.corpus import Corpus
from cobol_archaeologist.rules import VERSIONS, Reading, Rule
from cobol_archaeologist.static import Analysis

ROOT = Path(__file__).resolve().parents[2]
BINDINGS = ROOT / "data" / "bindings"
PROGRAMS = ROOT / "data" / "programs"
SEED = PROGRAMS / "seed"
OUT = ROOT / "data" / "detect"
STEP = {"int": Decimal(1), "amount": Decimal("0.01"), "pct": Decimal("0.01")}


def bindings() -> list[Path]:
    """Every binding file (``unbound.json`` is the list of the rest)."""
    return sorted(p for p in BINDINGS.glob("*.json") if p.stem.isupper())


def program_of(name: str) -> Path:
    for folder in ("seed", "temporal", "growth", "accounts"):
        path = PROGRAMS / folder / f"{name}.cbl"
        if path.exists():
            return path
    raise FileNotFoundError(name)


def program_constants(analysis: Analysis) -> set[Decimal]:
    """Numbers in the code and in VALUE clauses no statement changes
    (copybooks included)."""
    found = sweep.constants(analysis.source)
    for constant in analysis.constants.values():
        try:
            found.add(Decimal(str(constant.value)))
        except ArithmeticError:
            continue
    return found


def _marks(rule: Rule) -> tuple[dict[str, set[Decimal]], dict[str, set[Decimal]]]:
    """Marks of the version in force, and marks only earlier versions had."""
    now = {k: {Decimal(str(m)) for m in v} for k, v in rule.marks.items()}
    old: dict[str, set[Decimal]] = {}
    for version in VERSIONS[rule.id]:
        if version.effective >= rule.effective:
            continue
        for k, v in version.marks.items():
            stale = {Decimal(str(m)) for m in v} - now.get(k, set())
            if stale:
                old.setdefault(k, set()).update(stale)
    return now, old


PERIOD_SCAN = 1100  # days: more than three years, past any period encoded
SHIFTS = (0, 17, 47)  # days the start moves, to see whether an edge moves with it


def _flip(at: Callable[[int], Any], lo: int, hi: int) -> int | None:
    """The first step in ``(lo, hi]`` where ``at`` differs from ``at(lo)``,
    by bisection (one flip is assumed); None if ``at(hi)`` is the same."""
    first = at(lo)
    if at(hi) == first:
        return None
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if at(mid) == first:
            lo = mid
        else:
            hi = mid
    return hi


def _scan(
    rule: Rule, spec: str, x: dict[str, Any]
) -> tuple[Callable[[int], dict[str, Any]], int, str] | None:
    """How to move ``x`` along one of ``rule.edges``: the input at step k,
    the last step to look at, and the unit."""
    kinds = {v.name: v.kind for v in rule.inputs}
    if "->" in spec:
        start, end = spec.split("->")
        return (
            lambda k: {**x, end: x[start] + dt.timedelta(days=k)},
            PERIOD_SCAN,
            "days",
        )
    if kinds.get(spec) not in STEP or not rule.marks.get(spec):
        return None
    step = STEP[kinds[spec]]
    top = int(2 * max(Decimal(str(m)) for m in rule.marks[spec]) / step) + 2

    def at(k: int) -> dict[str, Any]:
        value = k * step if kinds[spec] != "int" else k
        return {**x, spec: value}

    return at, top, f"steps of {step}"


def _whole_months(starts: list[dt.date], flips: list[int]) -> int | None:
    """The n for which every flip falls within a day of ``n`` calendar
    months from its start, if there is one."""
    if not starts:
        return None
    for n in range(1, 61):
        if all(
            abs((s + dt.timedelta(days=q) - rules.add_months(s, n)).days) <= 1
            for s, q in zip(starts, flips, strict=True)
        ):
            return n
    return None


def _edges_at(
    t: prove.Target, spec: str, x: dict[str, Any], out: str
) -> tuple[int, list[int], str] | None:
    """From input ``x``, moving ``spec``: the step where the program's
    ``out`` flips, the steps where each reading's requirement on it flips,
    and the unit. None if either has no flip in range."""
    rule = t.rule
    how = _scan(rule, spec, x)
    if how is None:
        return None
    move, top, unit = how

    def required(reading: Reading, k: int) -> str:
        y = move(k)
        if not rule.valid(y):
            return "invalid"
        allowed = reading(y).get(out)
        return allowed.text if allowed else "anything"

    rule_edges = sorted(
        {
            e
            for reading in rule.readings.values()
            if (e := _flip(lambda k, r=reading: required(r, k), 0, top)) is not None
        }
    )
    if not rule_edges:
        return None
    cache: dict[int, Any] = {}

    def ran(k: int) -> Any:
        if k not in cache:
            try:
                lines = t.interface.lines(t.binding.complete(rule, move(k)))
            except ValueError:
                cache[k] = "unrepresentable"
                return cache[k]
            seen = t.interface.execute(t.build, lines)
            cache[k] = (
                "no output" if seen.abended or seen.rejected else seen.outputs.get(out)
            )
        return cache[k]

    p = _flip(ran, 0, min(top, 2 * max(rule_edges) + 30))
    return None if p is None else (p, rule_edges, unit)


def edge_class(f: prove.Finding, t: prove.Target, out: str) -> tuple[str, str] | None:
    """A19: where the program's ``out`` flips, against where the rule's
    requirement on it does, moving one of ``rule.edges`` from the failing
    input. Within one step of the rule's edge: D5, the right value compared
    wrongly. A constant distance from every start, in days or in whole
    calendar months: D1, a different value. A distance that moves with the
    start date otherwise: D5, the edge computed wrongly. None when the
    program has no edge in range."""
    for spec in t.rule.edges:
        period = "->" in spec
        shifts = SHIFTS if period else (0,)
        found: list[tuple[int, list[int], str]] = []
        starts: list[dt.date] = []
        for shift in shifts:
            x = dict(f.inputs)
            if period and shift:
                for name in spec.split("->"):
                    x[name] = x[name] + dt.timedelta(days=shift)
            if period:
                starts.append(x[spec.split("->")[0]])
            at = _edges_at(t, spec, x, out)
            if at is None:
                break
            found.append(at)
        if len(found) != len(shifts):
            continue
        p, edges, unit = found[0]
        flips = [q for q, _, _ in found]
        rule_edges = [es for _, es, _ in found]
        if any(abs(p - e) <= 1 for e in edges):
            return "D5", (
                f"moving {spec}, {out} flips at {p} ({unit}); the rule's edge is "
                f"at {edges}: the right value, compared wrongly"
            )
        if len({q - es[0] for q, es in zip(flips, rule_edges, strict=True)}) == 1:
            return "D1", (
                f"moving {spec}, {out} flips at {p} ({unit}); the rule's edge is "
                f"at {edges}: a different value"
            )
        months = _whole_months(starts, flips)
        if months is not None:
            return "D1", (
                f"moving {spec}, {out} flips {months} calendar months from every "
                f"start; the rule's edges are at {rule_edges} days: a different value"
            )
        return "D5", (
            f"moving {spec}, {out} flips at {flips} from starts {list(shifts)} days "
            f"apart; the rule's edges are at {rule_edges}: the edge is computed wrongly"
        )
    return None


def classify(
    f: prove.Finding,
    binding: Binding,
    rule: Rule,
    analysis: Analysis,
    t: prove.Target | None = None,
) -> tuple[str, str]:
    """The drift class of a finding and the evidence for it, in order:
    D6 dead code, D2 missing dependence, D4 reference data, D3 two versions,
    D5 boundary, D1 stale value. "unclassified" when none applies. A rule
    with ``edges`` (A19) is classed D5 or D1 by :func:`edge_class` first."""
    outputs = sorted({o for broken in f.required.values() for o in broken})
    fields = [binding.display[o]["field"] for o in outputs if o in binding.display]
    near = (f.neighbour or {}).get("inputs") or {}
    differing = {k for k in f.inputs if k in near and near[k] != f.inputs[k]}

    for field in fields:
        _, units = analysis.slice(field)
        never = [u.line_start for u in units if analysis.never_runs(u.line_start)]
        if never:
            return "D6", f"{field} is set by code that never runs (lines {never})"

    if f.kind == "invariance":
        var = next(iter(f.required["all"].values())).removeprefix("must not depend on ")
        return "D2", f"the output changes with {var}"
    for line in binding.accept:
        if "input" not in line:
            continue
        for field in fields:
            if not analysis.depends(field, line["field"]):
                return (
                    "D2",
                    f"{field} never depends on {line['field']} ({line['input']})",
                )
    unread = {v.name for v in rule.inputs} - binding.bound_inputs()
    unread -= set(binding.assume) | set(binding.same)
    if differing and differing <= unread:
        return (
            "D2",
            f"the outcome turns on {sorted(differing)}, which the program never reads",
        )

    kinds = {v.name: v.kind for v in rule.inputs}
    for name in sorted(differing):
        if kinds.get(name) == "enum" and name in binding.bound_inputs():
            return "D4", f"{name}={f.inputs[name]} is handled unlike {near[name]}"

    if rule.edges and t is not None:
        for out in outputs:
            found = edge_class(f, t, out)
            if found:
                return found

    constants = program_constants(analysis)
    now, old = _marks(rule)
    for name, stale in old.items():
        held_old = stale & constants
        held_now = now.get(name, set()) & constants
        if held_old and held_now:
            return "D3", (
                f"the program holds {sorted(map(str, held_old))} (an earlier version's "
                f"mark for {name}) and {sorted(map(str, held_now))} (the current one)"
            )
    for name, marks in now.items():
        if name not in f.inputs or name not in near or kinds[name] not in STEP:
            continue
        x, n = Decimal(str(f.inputs[name])), Decimal(str(near[name]))
        for m in marks & constants:
            if abs(x - m) <= STEP[kinds[name]] and (x - m) * (n - m) <= 0 and x != n:
                return "D5", f"{name}={x} fails next to the mark {m}; {n} passes"
    for version in VERSIONS[rule.id]:
        if version.effective >= rule.effective or version.source != "primary":
            continue
        try:
            met = version.valid(f.inputs) and not version.breaks_every_reading(
                f.inputs, f.outputs
            )
        except KeyError:  # the version reads other inputs
            continue
        if met:
            return "D1", f"the run meets the version in force from {version.effective}"
    for name, stale in old.items():
        held = stale & constants
        if held:
            return "D1", (
                f"the program holds {sorted(map(str, held))}, an earlier version's "
                f"mark for {name}"
            )
    for name, marks in now.items():
        if name in f.inputs and kinds[name] in STEP:
            x = Decimal(str(f.inputs[name]))
            if all(abs(x - m) > STEP[kinds[name]] for m in marks):
                return "D1", f"fails at {name}={x}, away from the marks {sorted(marks)}"
    return "unclassified", "no class's evidence applies"


def detect(path: Path) -> dict[str, Any]:
    binding = Binding.load(path, ROOT)
    program = program_of(path.stem)
    include = (
        Corpus(binding.corpus).include if binding.corpus else [program.parent, SEED]
    )
    t = prove.target(binding, program, include)
    xs = sweep.inputs(
        t.rule, program.read_text(encoding="utf-8"), binding.bound_inputs()
    )
    observations, unrepresentable = prove.observe(t.build, t.interface, t.rule, xs)
    check = prove.judge(t, observations)
    analysis = Analysis(program, include)
    findings = []
    for f in check.findings:
        cls, evidence = classify(f, binding, t.rule, analysis, t)
        findings.append({**f.to_json(), "class": cls, "evidence": evidence})
    judged = [o for o in observations if not o.abended and not o.rejected and o.outputs]
    some = [
        o
        for o in judged
        if t.rule.broken(o.x, o.outputs)
        and not t.rule.breaks_every_reading(o.x, o.outputs)
    ]
    return {
        "program": str(program.relative_to(ROOT)).replace("\\", "/"),
        "rule": t.rule.id,
        "effective": t.rule.effective,
        "runs": check.runs,
        "unrepresentable": unrepresentable,
        "abends": check.abends,
        "rejected": check.rejected,
        "unreproducible": check.unreproducible,
        "findings": findings,
        "depends_on_reading": {
            "runs": len(some),
            "example": (
                {
                    "inputs": {k: value_to_json(v) for k, v in some[0].x.items()},
                    "outputs": {
                        k: value_to_json(v) for k, v in some[0].outputs.items()
                    },
                    "broken": sorted(t.rule.broken(some[0].x, some[0].outputs)),
                }
                if some
                else None
            ),
        },
    }


def report(results: list[dict[str, Any]], unbound: dict[str, str]) -> str:
    lines = [
        "# A7 detection results",
        "",
        (
            "Generated by `python -m cobol_archaeologist.detect`. Sweep inputs only; "
            "every rule judged in the version in force on the anchor date."
        ),
        "",
        "| Program | Rule | Runs | Finding | Class | Evidence | Depends on reading |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in results:
        name = r["program"].rsplit("/", 1)[-1].removesuffix(".cbl")
        dor = r["depends_on_reading"]["runs"] or ""
        runs = f"{r['runs']}" + (f" ({r['abends']} abended)" if r["abends"] else "")
        if not r["findings"]:
            lines.append(f"| {name} | {r['rule']} | {runs} | none | | | {dor} |")
        for f in r["findings"]:
            shown = ", ".join(f"{k}={v}" for k, v in f["inputs"].items())
            status = f["kind"] if f["proven"] else f"{f['kind']} (not proven)"
            lines.append(
                f"| {name} | {r['rule']} | {runs} | {status}: {shown} | "
                f"{f['class']} | {f['evidence']} | {dor} |"
            )
    proven = [f for r in results for f in r["findings"] if f["proven"]]
    with_findings = sum(any(f["proven"] for f in r["findings"]) for r in results)
    lines += [
        "",
        (
            f"{len(results)} programs bound; {with_findings} with proven findings "
            f"({len(proven)} findings); {len(unbound)} programs not bound."
        ),
        "",
        "## Not bound",
        "",
        "| Program | Why |",
        "| --- | --- |",
        *(f"| {k} | {v} |" for k, v in unbound.items()),
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    paths = bindings()
    if argv:
        paths = [p for p in paths if p.stem in set(argv)]
    results = []
    for path in paths:
        result = detect(path)
        results.append(result)
        classes = " ".join(
            f"{f['class']}{'' if f['proven'] else '?'}" for f in result["findings"]
        )
        dor = result["depends_on_reading"]["runs"]
        print(
            f"{path.stem:10} {result['rule']:22} {classes or '-':12} dor={dor}",
            flush=True,
        )
    if argv:
        return 0
    unbound = json.loads((BINDINGS / "unbound.json").read_text(encoding="utf-8"))
    OUT.mkdir(exist_ok=True)
    (OUT / "results.json").write_text(
        json.dumps(results, indent=1) + "\n", encoding="utf-8"
    )
    (OUT / "results.md").write_text(report(results, unbound), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
