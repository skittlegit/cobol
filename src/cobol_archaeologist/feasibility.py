"""A1: can GnuCOBOL runs against executable rules catch planted drift?

Runs every case (conformant base programs, the labelled mutants in
``data/feasibility/mutants.jsonl``, and the curated drift already in the seed
programs) under three input sets:

- ``sweep``: the mechanical sweep alone;
- ``sweep+claude``: the sweep plus Claude's inputs, written per base program
  before the mutants existed;
- ``deep``: both plus random inputs. Not an arm: it checks the labels, by
  finding violations the arms missed and showing whether a mutant changes
  any output at all.

Writes ``data/feasibility/results.json`` and ``results.md``.

    python -m cobol_archaeologist.feasibility
"""

from __future__ import annotations

import datetime as dt
import json
import random
import shutil
import sys
import tempfile
import zlib
from collections import Counter
from decimal import Decimal
from pathlib import Path
from typing import Any

from cobol_archaeologist import prove, sweep
from cobol_archaeologist.bind import Binding, inputs_from_json
from cobol_archaeologist.packs import rule as get_rule
from cobol_archaeologist.rules import Rule

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "feasibility"
SEED = ROOT / "data" / "programs" / "seed"
RANDOM_INPUTS = 2000
ARMS = ("sweep", "sweep+claude")

# Drift already in the seed programs: (binding, program, rule version,
# expect, the base program whose Claude inputs apply).
REAL = [
    ("LATEFEE1", "data/programs/seed/LATEFEE1.cbl", None, "violation", "LATEFEE2"),
    ("BOIDENT1", "data/programs/seed/BOIDENT1.cbl", None, "violation", "BOIDENT1"),
    (
        "BOIDENT1",
        "data/programs/seed/BOIDENT1.cbl",
        "2023-10-16",
        "compliant",
        "BOIDENT1",
    ),
    ("GRVAGE1", "data/programs/seed/GRVAGE1.cbl", None, "violation", "GRVAGE1"),
]


def random_inputs(rule: Rule, n: int, seed: int) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        x: dict[str, Any] = {}
        first_date: dt.date | None = None
        for var in rule.inputs:
            if var.kind == "int":
                x[var.name] = (
                    rng.randint(0, 60) if rng.random() < 0.7 else rng.randint(0, 9999)
                )
            elif var.kind == "amount":
                top = rng.choice((100, 10_000, 1_000_000))
                x[var.name] = Decimal(rng.randint(0, top * 100)) / 100
            elif var.kind == "pct":
                x[var.name] = Decimal(rng.randint(0, 10_000)) / 100
            elif var.kind == "bool":
                x[var.name] = rng.random() < 0.5
            elif var.kind == "enum":
                x[var.name] = rng.choice(var.values)
            elif var.kind == "date":
                if first_date is None:
                    first_date = dt.date(2026, 1, 1) + dt.timedelta(
                        rng.randint(0, 1100)
                    )
                    x[var.name] = first_date
                else:
                    x[var.name] = first_date + dt.timedelta(rng.randint(0, 120))
        out.append(x)
    return out


def _key(x: dict[str, Any]) -> tuple:
    return tuple(sorted((k, str(v)) for k, v in x.items()))


def _variant(base: Path, mutant: dict[str, Any] | None, work: Path) -> Path:
    """The program to run: the base, or a copy with the mutant applied in
    ``work`` (which comes first on the copybook path)."""
    if mutant is None:
        return base
    target = base.parent / mutant["file"]
    lines = target.read_text(encoding="utf-8").splitlines(keepends=True)
    line = lines[mutant["line"] - 1]
    if line.count(mutant["before"]) != 1:
        raise ValueError(f"{mutant['id']}: {mutant['before']!r} not once on its line")
    lines[mutant["line"] - 1] = line.replace(mutant["before"], mutant["after"])
    (work / mutant["file"]).write_text("".join(lines), encoding="utf-8")
    if mutant["file"] != base.name:
        shutil.copy(base, work / base.name)
    return work / base.name


def run_case(
    binding: Binding,
    program: Path,
    copybooks: list[Path],
    claude: list[dict[str, Any]],
    seed: int,
) -> tuple[dict[str, Any], dict[tuple, dict[str, Any]]]:
    t = prove.target(binding, program, copybooks)
    source = program.read_text(encoding="utf-8")
    swept = sweep.inputs(t.rule, source, binding.bound_inputs())
    arms = {"sweep": swept, "sweep+claude": swept + claude}
    deep = swept + claude + random_inputs(t.rule, RANDOM_INPUTS, seed)
    observations, unrepresentable = prove.observe(t.build, t.interface, t.rule, deep)
    by_key = {
        _key({k: v for k, v in o.x.items() if k not in binding.assume}): o
        for o in observations
    }
    result: dict[str, Any] = {"unrepresentable": unrepresentable}
    for arm, xs in {**arms, "deep": deep}.items():
        keys = {
            _key({k: v for k, v in x.items() if k not in binding.assume}) for x in xs
        }
        subset = [o for k, o in by_key.items() if k in keys]
        check = prove.judge(t, subset)
        result[arm] = {
            "runs": check.runs,
            "found": bool(check.findings),
            "findings": [f.to_json() for f in check.findings],
        }
    outputs = {k: o.outputs for k, o in by_key.items()}
    return result, outputs


def main(argv: list[str]) -> int:
    only = set(argv)
    mutants = [
        json.loads(line) for line in (DATA / "mutants.jsonl").read_text().splitlines()
    ]
    cases: list[dict[str, Any]] = []
    bases = sorted({m["base"] for m in mutants})
    for name in bases:
        cases.append(
            {"id": f"{name}-base", "base": name, "kind": "base", "expect": "compliant"}
        )
    for m in mutants:
        cases.append({**m, "kind": "mutant"})
    for name, program, effective, expect, inputs_of in REAL:
        cases.append(
            {
                "id": f"{name}-seed" + (f"@{effective}" if effective else ""),
                "base": name,
                "kind": "real",
                "program": program,
                "effective": effective,
                "expect": expect,
                "inputs_of": inputs_of,
            }
        )
    if only:
        cases = [c for c in cases if c["id"] in only or c["base"] in only]

    base_outputs: dict[str, dict[tuple, dict[str, Any]]] = {}
    results = []
    for case in cases:
        binding = Binding.load(ROOT / "data" / "bindings" / f"{case['base']}.json")
        if case["kind"] == "real":
            binding.effective = case["effective"]
        rule = get_rule(binding.rule, binding.effective, binding.pack)
        claude_path = (
            DATA / "claude_inputs" / f"{case.get('inputs_of', case['base'])}.json"
        )
        claude = inputs_from_json(rule, json.loads(claude_path.read_text()))
        with tempfile.TemporaryDirectory(prefix="a1_") as tmp:
            work = Path(tmp)
            base_program = binding.program
            if case["kind"] == "real":
                program = ROOT / case["program"]
            else:
                program = _variant(
                    base_program, case if case["kind"] == "mutant" else None, work
                )
            copybooks = [work, SEED] if case["kind"] == "mutant" else [SEED]
            outcome, outputs = run_case(
                binding,
                program,
                copybooks,
                claude,
                seed=zlib.crc32(case["base"].encode()),
            )
        if case["kind"] == "base":
            base_outputs[case["base"]] = outputs
        if case["kind"] == "mutant" and case["base"] in base_outputs:
            reference = base_outputs[case["base"]]
            outcome["observable"] = any(
                reference.get(k) is not None and reference[k] != v
                for k, v in outputs.items()
            )
        results.append(
            {
                **{
                    k: case.get(k)
                    for k in (
                        "id",
                        "base",
                        "kind",
                        "operator",
                        "expect",
                        "class",
                        "why",
                        "effective",
                    )
                },
                **outcome,
            }
        )
        verdicts = " ".join(
            f"{arm}={'F' if outcome[arm]['found'] else '-'}" for arm in (*ARMS, "deep")
        )
        print(f"{case['id']:24} expect={case['expect']:10} {verdicts}", flush=True)

    (DATA / "results.json").write_text(
        json.dumps(results, indent=1) + "\n", encoding="utf-8"
    )
    (DATA / "results.md").write_text(report(results), encoding="utf-8")
    return 0


def report(results: list[dict[str, Any]]) -> str:
    def rate(rows: list[dict[str, Any]], arm: str) -> str:
        found = sum(r[arm]["found"] for r in rows)
        return f"{found}/{len(rows)}"

    planted = [
        r for r in results if r["kind"] == "mutant" and r["expect"] == "violation"
    ]
    clean = [r for r in results if r["expect"] in ("compliant", "equivalent")]
    real = [r for r in results if r["kind"] == "real"]
    lines = [
        "# A1 feasibility results",
        "",
        "Generated by `python -m cobol_archaeologist.feasibility`.",
        "",
        "| Measure | Sweep | Sweep + Claude | Deep (label check) |",
        "| --- | --- | --- | --- |",
        f"| Planted violations found | {rate(planted, 'sweep')} | {rate(planted, 'sweep+claude')} | {rate(planted, 'deep')} |",
        f"| Findings on compliant or equivalent cases | {rate(clean, 'sweep')} | {rate(clean, 'sweep+claude')} | {rate(clean, 'deep')} |",
        f"| Curated drift found as expected | {sum(r['sweep']['found'] == (r['expect'] == 'violation') for r in real)}/{len(real)} | {sum(r['sweep+claude']['found'] == (r['expect'] == 'violation') for r in real)}/{len(real)} | {sum(r['deep']['found'] == (r['expect'] == 'violation') for r in real)}/{len(real)} |",
        f"| Runs (total) | {sum(r['sweep']['runs'] for r in results)} | {sum(r['sweep+claude']['runs'] for r in results)} | {sum(r['deep']['runs'] for r in results)} |",
        "",
        "## Planted violations by operator",
        "",
        "| Operator | Sweep | Sweep + Claude |",
        "| --- | --- | --- |",
    ]
    for op, _ in sorted(Counter(r["operator"] for r in planted).items()):
        rows = [r for r in planted if r["operator"] == op]
        lines.append(f"| {op} | {rate(rows, 'sweep')} | {rate(rows, 'sweep+claude')} |")
    lines += [
        "",
        "## Every case",
        "",
        "| Case | Expect | Observable | Sweep | Sweep + Claude | Deep |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in results:
        obs = {True: "yes", False: "no", None: ""}[r.get("observable")]
        mark = {True: "found", False: "-"}
        lines.append(
            f"| {r['id']} | {r['expect']} | {obs} | {mark[r['sweep']['found']]} | {mark[r['sweep+claude']['found']]} | {mark[r['deep']['found']]} |"
        )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
