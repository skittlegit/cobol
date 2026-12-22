"""A8: Claude's inputs, aimed at what the sweep leaves untried.

A separate Claude session, offline and with file tools only, gets a packet
per bound program: its source, copybooks and called programs, its binding,
the rulebook, and what the sweep did (the values it tried, the statements it
never ran). It writes up to :data:`PER_PROGRAM` rule inputs per program into
``inputs/<PROGRAM>.json``. It never sees a mutant or a finding.

- ``packet <folder>`` writes the session's folder.
- ``coverage`` runs the sweep and then the sweep plus Claude's inputs on
  every bound program, under traces, and records the statements each
  reaches and the findings each proves (``data/directed/coverage.json``).
- ``compare`` plants drift with the A6 operators in the programs A7 found
  conformant (a fixed dev seed) and runs two arms at an equal run budget:
  the sweep plus Claude's inputs, and the sweep plus as many random inputs.
  It writes ``data/directed/compare.json`` and ``results.md``.

    python -m cobol_archaeologist.directed packet|coverage|compare
"""

from __future__ import annotations

import json
import random
import shutil
import sys
import tempfile
import zlib
from pathlib import Path
from typing import Any

from cobol_archaeologist import cobc, detect, mutate, prove, sweep
from cobol_archaeologist.bind import Binding, inputs_from_json, value_to_json
from cobol_archaeologist.feasibility import random_inputs
from cobol_archaeologist.packs import rulebook
from cobol_archaeologist.rules import Rule
from cobol_archaeologist.static import Analysis
from cobol_archaeologist.stats import mcnemar_exact

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "directed"
INPUTS = OUT / "session" / "inputs"
SEED = ROOT / "data" / "programs" / "seed"
PER_PROGRAM = 15
DEV_SEED = 8  # fixed before any mutant was drawn
MUTANTS_PER_PROGRAM = 6


# ------------------------------------------------------------- the session


TASK = f"""# Write test inputs for COBOL programs

Each folder in `programs/` holds one COBOL program that implements a rule
about credit cards or KYC, as written by an Indian bank. Next to it:

- `binding.json`: how the rule's inputs become the lines the program
  ACCEPTs, and how its DISPLAY lines become the rule's outputs. Rule inputs
  the binding does not use are facts about the world the program does not
  see; they still count when the run is judged.
- `sweep.json`: the inputs a mechanical sweep already tries: for each rule
  input, the values it uses, and the statements (source line numbers) that
  none of its runs execute.
- The source, its copybooks and any program it calls.

`rules.py` (in this folder) is the rulebook every run is judged by: each
rule's `readings` say what an output must be for given inputs, `valid` says
which inputs can happen at all, and `marks` are the rule's own thresholds.
A run is a finding only if its outputs break every reading.

**Your task.** For each program, write `inputs/<PROGRAM>.json`: a JSON list
of at most {PER_PROGRAM} objects, each giving a value for every input of the
program's rule (`interface` in `sweep.json` lists them with their kinds).
Write dates as `"YYYY-MM-DD"`, amounts and percentages as strings such as
`"10.50"`, booleans as `true`/`false`, enums as one of the listed values.
Every input must be valid for the rule and representable by the program
(fit its PICTURE; the binding shows which field each input feeds).

Choose inputs the sweep does not already try that are most likely to show
the program breaking the rule, or to run statements the sweep never runs.
Read the program's conditions and constants against the rule: look for
values between a program's threshold and the rule's, for ranges the program
cannot represent at the marks, for combinations of inputs the sweep does
not pair, and for branches no sweep input enters. Explain nothing in the
JSON; put any notes in `notes/<PROGRAM>.md` if you want.

You cannot run anything. Work only from the files here. Do every program.
When all are done, write `DONE.md` listing each program and how many inputs
you wrote for it.
"""


def _interface(rule: Rule) -> list[dict[str, Any]]:
    return [
        {
            "name": v.name,
            "kind": v.kind,
            **({"values": list(v.values)} if v.values else {}),
        }
        for v in rule.inputs
    ]


def _swept(path: Path) -> tuple[Binding, prove.Target, list[dict[str, Any]]]:
    binding = Binding.load(path)
    program = detect.program_of(path.stem)
    t = prove.target(binding, program, [program.parent, SEED])
    xs = sweep.inputs(
        t.rule, program.read_text(encoding="utf-8"), binding.bound_inputs()
    )
    return binding, t, xs


def statements(t: prove.Target) -> dict[int, str]:
    """Statement lines of the program that static analysis says can run.
    ELSE and WHEN are left out: a trace shows the statements under them."""
    analysis = Analysis(t.program, t.include)
    model = analysis._model
    out = {}
    for u in model.units:
        if u.kind in ("ELSE", "WHEN") or analysis.never_runs(u.line_start):
            continue
        # A nested IF's unit starts on the ELSE before it; the trace shows
        # the IF on its own line.
        rows = u.text.splitlines()
        skip = next(
            (i for i, row in enumerate(rows) if row.strip().upper() != "ELSE"),
            0,
        )
        out[u.line_start + skip] = rows[skip].strip() if rows else ""
    return out


def reached(t: prove.Target, xs: list[dict[str, Any]]) -> set[int]:
    """Program lines the inputs execute, from traced runs."""
    traced = t.interface.compile(t.program, t.include, t.modules, trace=True)
    name = t.program.name.upper()
    lines: set[int] = set()
    seen: set[tuple[str, ...]] = set()
    for x in xs:
        full = t.binding.complete(t.rule, x)
        if not t.rule.valid(full):
            continue
        try:
            key = tuple(t.interface.lines(full))
        except ValueError:
            continue
        if key in seen:
            continue
        seen.add(key)
        run = t.interface.execute(traced, list(key)).run
        lines |= {line for file, line in run.reached() if file == name}
    return lines


def write_program(
    dest: Path, binding_path: Path, t: prove.Target, xs: list[dict[str, Any]]
) -> None:
    """One program's folder of a session packet: its source, copybooks and
    called programs, its binding and ``sweep.json``."""
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy(t.program, dest / t.program.name)
    for extra in [*cobc._copybooks(t.program.read_text(), t.include), *t.modules]:
        shutil.copy(extra, dest / Path(extra).name)
    data = json.loads(binding_path.read_text(encoding="utf-8"))
    data["program"] = t.program.name
    (dest / "binding.json").write_text(json.dumps(data, indent=2) + "\n")
    runs = statements(t)
    missed = sorted(set(runs) - reached(t, xs))
    tried = {
        v.name: sorted(
            {json.dumps(value_to_json(x[v.name])) for x in xs if v.name in x}
        )
        for v in t.rule.inputs
    }
    (dest / "sweep.json").write_text(
        json.dumps(
            {
                "rule": t.rule.id,
                "version in force": t.rule.effective,
                "interface": _interface(t.rule),
                "values tried": {
                    k: [json.loads(v) for v in vs] for k, vs in tried.items()
                },
                "inputs tried": len(xs),
                "statements never run": {str(n): runs[n] for n in missed},
            },
            indent=2,
        )
        + "\n"
    )


def packet(folder: Path) -> None:
    folder = Path(folder)
    (folder / "programs").mkdir(parents=True, exist_ok=True)
    (folder / "inputs").mkdir(exist_ok=True)
    (folder / "rules.py").write_text(rulebook(), encoding="utf-8")
    for path in detect.bindings():
        _binding, t, xs = _swept(path)
        write_program(folder / "programs" / path.stem, path, t, xs)
    (folder / "TASK.md").write_text(TASK)


def valid_inputs(rule: Rule, rows: list[Any]) -> list[dict[str, Any]]:
    """The rows that name exactly the rule's inputs and parse, as inputs;
    the rest are dropped, never repaired."""
    names = {v.name for v in rule.inputs}
    out = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != names:
            continue
        try:
            [x] = inputs_from_json(rule, [row])
        except (ValueError, TypeError, ArithmeticError, KeyError):
            continue
        out.append(x)
    return out


def claude_inputs(name: str, rule: Rule) -> list[dict[str, Any]]:
    """The session's inputs for ``name``, valid ones only, at most
    :data:`PER_PROGRAM`; [] if it wrote none."""
    path = INPUTS / f"{name}.json"
    if not path.exists():
        return []
    rows = json.loads(path.read_text(encoding="utf-8"))[:PER_PROGRAM]
    return valid_inputs(rule, rows)


# ------------------------------------------------------------- coverage


def coverage() -> list[dict[str, Any]]:
    rows = []
    for path in detect.bindings():
        if not (OUT / "session" / "programs" / path.stem).is_dir():
            continue  # bound after the session (A9)
        _binding, t, xs = _swept(path)
        mine = claude_inputs(path.stem, t.rule)
        runs = statements(t)
        before = reached(t, xs) & set(runs)
        after = reached(t, xs + mine) & set(runs)
        found = {}
        for arm, inputs in (("sweep", xs), ("sweep+claude", xs + mine)):
            obs, _ = prove.observe(t.build, t.interface, t.rule, inputs)
            check = prove.judge(t, obs)
            found[arm] = [f.kind for f in check.findings if f.proven]
        rows.append(
            {
                "program": path.stem,
                "rule": t.rule.id,
                "statements": len(runs),
                "sweep": len(before),
                "sweep+claude": len(after),
                "missed after": sorted(set(runs) - after),
                "claude inputs": len(mine),
                "findings": found,
            }
        )
        print(
            f"{path.stem:10} {len(before)}/{len(runs)} -> {len(after)}/{len(runs)} "
            f"claude={len(mine)} {found['sweep']} -> {found['sweep+claude']}",
            flush=True,
        )
    return rows


# ------------------------------------------------------------- comparison


def dev_mutants(conformant: list[str]) -> list[tuple[str, mutate.Mutant]]:
    """Drift mutants of the conformant programs and their copybooks, at most
    :data:`MUTANTS_PER_PROGRAM` each, drawn with :data:`DEV_SEED`."""
    rng = random.Random(DEV_SEED)
    out = []
    for name in conformant:
        program = detect.program_of(name)
        include = [program.parent, SEED]
        files = [program, *cobc._copybooks(program.read_text(), include)]
        found = [
            m
            for f in files
            for m in mutate.mutants(mutate.Source.read(f), mutate.DRIFT)
        ]
        rng.shuffle(found)
        out += [(name, m) for m in found[:MUTANTS_PER_PROGRAM]]
    return out


def _variant(name: str, m: mutate.Mutant, work: Path) -> tuple[Path, list[Path]]:
    program = detect.program_of(name)
    include = [program.parent, SEED]
    source = next(
        f
        for f in [program, *cobc._copybooks(program.read_text(), include)]
        if Path(f).name == m.file
    )
    (work / m.file).write_text(mutate.apply(Path(source).read_text(), m))
    if m.file != program.name:
        shutil.copy(program, work / program.name)
    return work / program.name, [work, *include]


def compare() -> list[dict[str, Any]]:
    results = json.loads((detect.OUT / "results.json").read_text(encoding="utf-8"))
    conformant = sorted(
        r["program"].rsplit("/", 1)[-1].removesuffix(".cbl")
        for r in results
        if not any(f["proven"] for f in r["findings"])
    )
    rows = []
    for name, m in dev_mutants(conformant):
        binding = Binding.load(detect.BINDINGS / f"{name}.json")
        with tempfile.TemporaryDirectory(prefix="a8_") as tmp:
            try:
                program, include = _variant(name, m, Path(tmp))
                t = prove.target(binding, program, include)
            except (RuntimeError, ValueError) as exc:
                rows.append({"program": name, **m.to_json(), "skipped": str(exc)[:200]})
                continue
            base = prove.target(binding, detect.program_of(name), include[1:])
            xs = sweep.inputs(t.rule, program.read_text(), binding.bound_inputs())
            mine = claude_inputs(name, t.rule)
            padding = random_inputs(t.rule, len(mine), zlib.crc32(m.id.encode()))
            deep = random_inputs(t.rule, 500, DEV_SEED)
            arms = {"sweep+claude": xs + mine, "sweep+random": xs + padding}
            row = {"program": name, **m.to_json()}
            for arm, inputs in arms.items():
                obs, _ = prove.observe(t.build, t.interface, t.rule, inputs)
                row[arm] = any(f.proven for f in prove.judge(t, obs).findings)
                row[f"{arm} runs"] = len({tuple(o.lines) for o in obs})
            every = xs + mine + padding + deep
            mine_obs, _ = prove.observe(t.build, t.interface, t.rule, every)
            base_obs, _ = prove.observe(base.build, base.interface, base.rule, every)
            before = {tuple(o.lines): o.outputs for o in base_obs}
            row["observable"] = any(
                tuple(o.lines) in before and before[tuple(o.lines)] != o.outputs
                for o in mine_obs
            )
        rows.append(row)
        print(
            f"{name:10} {m.operator:5} obs={row['observable']:d} "
            f"claude={row['sweep+claude']:d} random={row['sweep+random']:d}",
            flush=True,
        )
    return rows


MISSED_RANDOM = 2000


def missed() -> list[dict[str, Any]]:
    """Re-run every observable mutant both arms missed on the sweep, Claude's
    inputs and :data:`MISSED_RANDOM` more random inputs, and say whether any
    run breaks every reading, some readings, or none."""
    rows = json.loads((OUT / "compare.json").read_text())
    names = {r["program"] for r in rows}
    mutants = {m.id: (n, m) for n, m in dev_mutants(sorted(names))}
    out = []
    for r in rows:
        if not r.get("observable") or r["sweep+claude"] or r["sweep+random"]:
            continue
        name, m = mutants[r["id"]]
        binding = Binding.load(detect.BINDINGS / f"{name}.json")
        with tempfile.TemporaryDirectory(prefix="a8_") as tmp:
            program, include = _variant(name, m, Path(tmp))
            t = prove.target(binding, program, include)
            xs = sweep.inputs(t.rule, program.read_text(), binding.bound_inputs())
            every = (
                xs
                + claude_inputs(name, t.rule)
                + random_inputs(t.rule, MISSED_RANDOM, zlib.crc32(m.id.encode()))
            )
            obs, _ = prove.observe(t.build, t.interface, t.rule, every)
            judged = [o for o in obs if not o.abended and not o.rejected and o.outputs]
            check = prove.judge(t, obs)
        row = {
            "program": name,
            **m.to_json(),
            "runs": len({tuple(o.lines) for o in obs}),
            "every reading": sum(
                t.rule.breaks_every_reading(o.x, o.outputs) for o in judged
            ),
            "some readings": sum(bool(t.rule.broken(o.x, o.outputs)) for o in judged),
            "proven": any(f.proven for f in check.findings),
        }
        out.append(row)
        print(
            f"{name:10} {m.operator:5} every={row['every reading']} "
            f"some={row['some readings']} proven={row['proven']:d}",
            flush=True,
        )
    return out


def report(rows: list[dict[str, Any]], cover: list[dict[str, Any]]) -> str:
    judged = [r for r in rows if "skipped" not in r and r["observable"]]
    a = sum(r["sweep+claude"] for r in judged)
    b = sum(r["sweep+random"] for r in judged)
    only_claude = sum(r["sweep+claude"] and not r["sweep+random"] for r in judged)
    only_random = sum(r["sweep+random"] and not r["sweep+claude"] for r in judged)
    p = mcnemar_exact(only_claude, only_random)
    total = sum(c["statements"] for c in cover)
    lines = [
        "# A8 results: Claude's inputs",
        "",
        "Generated by `python -m cobol_archaeologist.directed`.",
        "",
        "## Coverage (statements that can run, bound programs)",
        "",
        "| Inputs | Statements run |",
        "| --- | --- |",
        f"| Sweep | {sum(c['sweep'] for c in cover)}/{total} |",
        f"| Sweep + Claude | {sum(c['sweep+claude'] for c in cover)}/{total} |",
        "",
        "Programs where Claude's inputs changed the findings: "
        + (
            ", ".join(
                f"{c['program']} ({c['findings']['sweep']} -> {c['findings']['sweep+claude']})"
                for c in cover
                if c["findings"]["sweep"] != c["findings"]["sweep+claude"]
            )
            or "none"
        ),
        "",
        "## Equal run budget on dev mutants",
        "",
        (
            f"{len(rows)} mutants drawn (dev seed {DEV_SEED}, at most "
            f"{MUTANTS_PER_PROGRAM} per conformant program); "
            f"{sum('skipped' in r for r in rows)} skipped (do not compile or bind); "
            f"{len(judged)} observable."
        ),
        "",
        "| Arm | Found |",
        "| --- | --- |",
        f"| Sweep + Claude | {a}/{len(judged)} |",
        f"| Sweep + random (same budget) | {b}/{len(judged)} |",
        "",
        (
            f"Discordant: {only_claude} found only with Claude's inputs, {only_random} "
            f"only with random ones; exact McNemar p = {p:.3g}."
        ),
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    if argv[:1] == ["packet"]:
        packet(Path(argv[1]))
        return 0
    OUT.mkdir(exist_ok=True)
    if argv[:1] == ["coverage"]:
        rows = coverage()
        (OUT / "coverage.json").write_text(json.dumps(rows, indent=1) + "\n")
        return 0
    if argv[:1] == ["compare"]:
        rows = compare()
        (OUT / "compare.json").write_text(json.dumps(rows, indent=1) + "\n")
        cover = json.loads((OUT / "coverage.json").read_text())
        (OUT / "results.md").write_text(report(rows, cover))
        return 0
    if argv[:1] == ["missed"]:
        rows = missed()
        (OUT / "missed.json").write_text(json.dumps(rows, indent=1) + "\n")
        return 0
    if argv[:1] == ["report"]:
        rows = json.loads((OUT / "compare.json").read_text())
        cover = json.loads((OUT / "coverage.json").read_text())
        (OUT / "results.md").write_text(report(rows, cover))
        return 0
    print("usage: directed packet <folder> | coverage | compare | missed | report")
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
