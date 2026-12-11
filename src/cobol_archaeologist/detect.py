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

import json
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

from cobol_archaeologist import prove, sweep
from cobol_archaeologist.bind import Binding, value_to_json
from cobol_archaeologist.corpus import Corpus
from cobol_archaeologist.rules import VERSIONS, Rule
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
    for folder in ("seed", "temporal", "growth"):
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


def classify(
    f: prove.Finding, binding: Binding, rule: Rule, analysis: Analysis
) -> tuple[str, str]:
    """The drift class of a finding and the evidence for it, in order:
    D6 dead code, D2 missing dependence, D4 reference data, D3 two versions,
    D5 boundary, D1 stale value. "unclassified" when none applies."""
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
        cls, evidence = classify(f, binding, t.rule, analysis)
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
