"""A11: patches for the proven real defects, and the patch gate.

A patch is ``data/fix/<PROGRAM>.json``:

- ``why``: the defect and what the patch changes;
- ``edits``: line edits in the A6 mutant shape (``file``, ``line``, ``end``,
  ``before``, ``after``), applied to the program or a copybook it copies;
- ``add`` (optional): new files from ``data/fix/files/``, such as a shared
  copybook the patch copies;
- ``binding`` (optional): keys that replace the binding's, for a patch that
  makes the program read an input it never read (a D2 fix changes the
  interface).

**Patch gate** (:func:`gate`). On the gate inputs, the patched program must:

1. compile;
2. have no run that breaks every reading of the rule, no pair of runs that
   breaks one of its invariances, and so no proven finding;
3. on every input where the original breaks no reading and no invariance,
   print the same outputs as the original;
4. abend on no input where the original did not.

The gate inputs are the sweep's inputs for the original and for the patched
source, every input Claude gave for the program (A8 and A10), the inputs of
its proven findings, and :data:`RANDOM` random inputs seeded by the program
name. For a rule with invariances, each input is also run with
:data:`NEIGHBOURS` nearest other values of the invariant input, taken from
the gate inputs, with five values spread across them, and with the value
of each other input of its kind. The rulebook decides every check; Claude writes only the patch.

    python -m cobol_archaeologist.fix [PROGRAM ...]
"""

from __future__ import annotations

import json
import sys
import tempfile
import zlib
from pathlib import Path
from typing import Any

from cobol_archaeologist import (
    benchmark,
    cobc,
    detect,
    directed,
    mutate,
    prove,
    stratum,
)
from cobol_archaeologist.bind import Binding, inputs_from_json
from cobol_archaeologist.feasibility import random_inputs
from cobol_archaeologist.rules import Rule

OUT = detect.ROOT / "data" / "fix"
RANDOM = 2000
NEIGHBOURS = 3
FILES = OUT / "files"


def patches() -> list[Path]:
    return sorted(p for p in OUT.glob("*.json") if p.stem.isupper())


def _edits(patch: dict[str, Any]) -> list[mutate.Mutant]:
    return [
        mutate.Mutant("FIX", e["file"], e["line"], e["end"], e["before"], e["after"])
        for e in patch["edits"]
    ]


def _sources(name: str) -> tuple[Path, list[Path]]:
    """The original program and its include path."""
    binding = Binding.load(detect.BINDINGS / f"{name}.json")
    if binding.corpus:
        _, program, include = stratum._setup(name)
        return program, include
    program = detect.program_of(name)
    return program, [program.parent, detect.SEED]


def patched(name: str, patch: dict[str, Any], work: Path) -> prove.Target:
    """The patched program compiled in ``work``; RuntimeError if it does not
    compile, ValueError if an edit does not match the source."""
    program, include = _sources(name)
    text = program.read_text(errors="replace")
    files = {
        Path(f).name: Path(f)
        for f in [
            program,
            *cobc._copybooks(text, include),
            *cobc.callees(program, include),
        ]
    }
    texts: dict[str, str] = {}
    for m in sorted(_edits(patch), key=lambda m: -m.line):  # bottom up
        text = texts.get(m.file) or files[m.file].read_text(errors="replace")
        texts[m.file] = mutate.apply(text, m)
    work.mkdir(parents=True, exist_ok=True)
    for file in patch.get("add", []):
        (work / file).write_text((FILES / file).read_text())
    for file, text in texts.items():
        (work / file).write_text(text)
    if program.name not in texts:
        (work / program.name).write_text(program.read_text(errors="replace"))
    data = json.loads((detect.BINDINGS / f"{name}.json").read_text(encoding="utf-8"))
    data.update(patch.get("binding", {}))
    (work / "binding.json").write_text(json.dumps(data))
    binding = Binding.load(work / "binding.json", root=detect.ROOT)
    return prove.target(binding, work / program.name, [work, *include])


def original(name: str) -> prove.Target:
    program, include = _sources(name)
    return prove.target(
        Binding.load(detect.BINDINGS / f"{name}.json"), program, include
    )


def known_inputs(name: str, rule: Rule) -> list[dict[str, Any]]:
    """Every input Claude gave for the program (A8, A10) and the inputs of
    its proven findings (A7, A10)."""
    rows: list[Any] = []
    a8 = directed.INPUTS / f"{name}.json"
    if a8.exists():
        rows += json.loads(a8.read_text(encoding="utf-8"))
    scores = benchmark.OUT / "scores.json"
    if scores.exists():
        for r in json.loads(scores.read_text(encoding="utf-8"))["rows"]:
            if r["kind"] == "base" and r["program"] == name:
                rows += r["session"]["inputs"]
                rows += [f["inputs"] for f in r["findings"]]
    for r in json.loads((detect.OUT / "results.json").read_text(encoding="utf-8")):
        if Path(r["program"]).stem == name:
            rows += [f["inputs"] for f in r["findings"]]
    out = []
    names = {v.name for v in rule.inputs}
    for row in rows:
        if isinstance(row, dict) and set(row) <= names:
            try:
                out += inputs_from_json(rule, [row])
            except (ValueError, TypeError, ArithmeticError, KeyError):
                continue
    return out


def _judged(o: prove.Observation) -> bool:
    return not o.abended and not o.rejected and bool(o.outputs)


def _key(o: prove.Observation) -> str:
    return json.dumps(prove._json(o.x), sort_keys=True)


def neighbours(rule: Rule, xs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Each input with an invariant input set to the :data:`NEIGHBOURS`
    nearest other values the inputs give it, and to the least, the
    greatest and the 10th, 50th and 90th percentile values, and to the value
    of each other input of its kind; valid ones only. Near values can round
    to the same output, far ones cannot."""
    out = []
    for var in rule.invariant_to:
        values = list(
            {json.dumps(prove._json(x[var])): x[var] for x in xs if var in x}.values()
        )
        numeric = values and not isinstance(values[0], (bool, str))
        spread = []
        if numeric:
            ordered = sorted(values)
            spread = [
                ordered[int(q * (len(ordered) - 1))] for q in (0, 0.1, 0.5, 0.9, 1)
            ]
        for x in xs:
            if var not in x:
                continue
            near = (
                sorted(values, key=lambda v, a=x[var]: abs(v - a))
                if numeric
                else values
            )
            found = 0
            for v in near:
                y = {**x, var: v}
                if y != x and rule.valid(y):
                    out.append(y)
                    found += 1
                    if found == NEIGHBOURS:
                        break
            kind = next(v.kind for v in rule.inputs if v.name == var)
            same = [x[u.name] for u in rule.inputs if u.kind == kind and u.name in x]
            for v in [*spread, *same]:
                y = {**x, var: v}
                if y != x and rule.valid(y):
                    out.append(y)
    return out


def variant_runs(rule: Rule, obs: list[prove.Observation]) -> set[str]:
    """Inputs whose run belongs to a pair that breaks an invariance: same
    inputs but for an invariant one, different outputs."""
    watched = rule.invariant_outputs or rule.outputs
    out: set[str] = set()
    for var in rule.invariant_to:
        groups: dict[str, list[prove.Observation]] = {}
        for o in obs:
            if _judged(o):
                rest = {k: v for k, v in o.x.items() if k != var}
                groups.setdefault(
                    json.dumps(prove._json(rest), sort_keys=True), []
                ).append(o)
        for group in groups.values():
            seen = {
                json.dumps(prove._json({k: o.outputs.get(k) for k in watched}))
                for o in group
            }
            if len(seen) > 1:
                out |= {_key(o) for o in group}
    return out


def gate(name: str) -> dict[str, Any]:
    """The patch gate for ``data/fix/<name>.json`` (see the module docstring)."""
    patch = json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))
    base = original(name)
    with tempfile.TemporaryDirectory(prefix="a11_") as tmp:
        try:
            t = patched(name, patch, Path(tmp))
        except (RuntimeError, ValueError) as exc:
            return {"program": name, "pass": False, "why": str(exc)[:300]}
        xs = [
            *benchmark.swept(base),
            *benchmark.swept(t),
            *known_inputs(name, base.rule),
            *random_inputs(base.rule, RANDOM, zlib.crc32(name.encode())),
        ]
        xs += neighbours(base.rule, xs)
        before, _ = prove.observe(base.build, base.interface, base.rule, xs)
        after, _ = prove.observe(t.build, t.interface, t.rule, xs)
        check = prove.judge(t, after)
    was = {_key(o): o for o in before}
    now = {_key(o): o for o in after}
    breaking = [
        o
        for o in now.values()
        if _judged(o) and t.rule.breaks_every_reading(o.x, o.outputs)
    ]
    varied_before = variant_runs(base.rule, before)
    varied_after = variant_runs(t.rule, after)
    failing = fixed = changed = abends = 0
    examples: list[dict[str, Any]] = []
    for key, b in was.items():
        o = now.get(key)
        if o is None:
            continue
        abends += o.abended and not b.abended
        if not _judged(b):
            continue
        if base.rule.breaks_every_reading(b.x, b.outputs) or key in varied_before:
            failing += 1
            fixed += (
                _judged(o)
                and not t.rule.broken(o.x, o.outputs)
                and key not in varied_after
            )
        elif not base.rule.broken(b.x, b.outputs) and (
            o.abended or o.outputs != b.outputs
        ):
            changed += 1
            if len(examples) < 3:
                examples.append(
                    {
                        "inputs": prove._json(b.x),
                        "before": prove._json(b.outputs),
                        "after": prove._json(o.outputs),
                        "abended": o.abended,
                    }
                )
    proven = [f for f in check.findings if f.proven]
    return {
        "program": name,
        "inputs": len(was),
        "original fails": failing,
        "fixed": fixed,
        "patched breaks every reading": len(breaking),
        "patched breaks an invariance": len(varied_after),
        "proven findings": len(proven),
        "other outputs changed": changed,
        "new abends": abends,
        "examples": examples,
        "pass": not breaking
        and not varied_after
        and not proven
        and not changed
        and not abends
        and failing > 0,
    }


def report(rows: list[dict[str, Any]]) -> str:
    out = ["# A11: patches", ""]
    out += [
        (
            "| Program | Inputs | Original fails | Fixed | Patched fails | Others changed "
            "| New abends | Pass |"
        ),
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        if "inputs" not in r:
            out.append(f"| {r['program']} | - | - | - | - | - | - | no: {r['why']} |")
            continue
        out.append(
            f"| {r['program']} | {r['inputs']} | {r['original fails']} "
            f"| {r['fixed']} | {r['patched breaks every reading'] + r['patched breaks an invariance']} "
            f"| {r['other outputs changed']} | {r['new abends']} | {'yes' if r['pass'] else 'no'} |"
        )
    passed = sum(r["pass"] for r in rows)
    out += ["", f"**{passed} of {len(rows)} patches pass the gate.**"]
    return "\n".join(out) + "\n"


def main(argv: list[str]) -> int:
    names = argv or [p.stem for p in patches()]
    rows = []
    for name in names:
        r = gate(name)
        rows.append(r)
        print(json.dumps({k: v for k, v in r.items() if k != "examples"}), flush=True)
    if not argv:
        (OUT / "results.json").write_text(json.dumps(rows, indent=1) + "\n")
        (OUT / "results.md").write_text(report(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
