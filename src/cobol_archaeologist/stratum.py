"""A9: the third-party stratum, programs Claude did not write.

The stratum is every bound corpus program: the bindings that name a
``corpus`` (CardDemo's CBTRN02C and CBACT04C; no other CardDemo batch program
decides anything a rule sets, and CBSA's pinned commit holds no programs). Its
mutants come from the A6 drift operators, on each program and the copybooks it
copies, deduplicated. Each site is sorted, before any is scored:

- ``never runs``: static analysis proves the edited code dead;
- ``not reached``: no sampled input runs the statement the edit is in, by
  traced runs of the base; the binding cannot show the edit;
- ``does not compile``;
- ``observable``: some input gives other rule outputs, with that input;
- ``hangs``: a run that times out where the base does not, before any
  output differs (the site is not run further: a loop may hang every input);
- ``abends only``: the only difference is a run that abends where the base
  does not (an abended run is never judged, so it can never be a finding);
- ``same outputs``: no input shows a difference.

The inputs are the sweep's and :data:`RANDOM` random ones drawn with
:data:`directed.DEV_SEED`. Reach and outputs both use :data:`SAMPLE` of their
distinct runs, drawn with the same seed: each corpus run builds its indexed
files, so every input costs several runs. A10 scores the violating sites
apart from the seed programs.

A mutant of a program that already has a proven finding (CBACT04C) is
detected only by a finding on an input the base passes: the base's failing
inputs are left out before the mutant is judged (:func:`detected`).

``label`` labels every observable site from the rulebook alone (violating,
depends on reading, or a conformant change; see :func:`label`), without
running detection, so the stratum stays unseen until A10 scores it.

Writes ``data/stratum/sites.json`` and ``data/stratum/results.md``.

    python -m cobol_archaeologist.stratum [sites|label]
"""

from __future__ import annotations

import json
import multiprocessing
import random
import re
import sys
import tempfile
import zlib
from collections import Counter
from pathlib import Path
from typing import Any

from cobol_archaeologist import cobc, detect, directed, mutate, prove, sweep
from cobol_archaeologist.bind import Binding
from cobol_archaeologist.corpus import Corpus
from cobol_archaeologist.feasibility import random_inputs
from cobol_archaeologist.static import Analysis

OUT = detect.ROOT / "data" / "stratum"
RANDOM = 200
SAMPLE = 200
WORKERS = 12
LABEL_RANDOM = 2000


def bound() -> list[str]:
    """Names of the bound corpus programs."""
    return [p.stem for p in detect.bindings() if Binding.load(p).corpus is not None]


def _setup(name: str) -> tuple[Binding, Path, list[Path]]:
    binding = Binding.load(detect.BINDINGS / f"{name}.json")
    program = detect.program_of(name)
    if binding.corpus is None:  # a seed program (A15)
        return binding, program, [program.parent, detect.SEED]
    return binding, program, Corpus(binding.corpus).include


def sites(
    name: str, operators: dict[str, mutate.Operator] | None = None
) -> list[mutate.Mutant]:
    """Every mutant the ``operators`` (the A6 drift ones by default) make on
    the program and the copybooks it copies."""
    _, program, include = _setup(name)
    files = [program, *cobc._copybooks(program.read_text(errors="replace"), include)]
    out = []
    for f in files:
        src = mutate.Source.read(f)
        out += mutate.dedupe(src, mutate.mutants(src, operators or mutate.DRIFT))
    return out


def inputs(t: prove.Target) -> list[dict[str, Any]]:
    source = t.program.read_text(errors="replace")
    xs = sweep.inputs(t.rule, source, t.binding.bound_inputs())
    return xs + random_inputs(t.rule, RANDOM, directed.DEV_SEED)


def _procedure_start(path: Path) -> int:
    for n, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
        if re.search(r"\bPROCEDURE\s+DIVISION\b", line[6:72], re.IGNORECASE):
            return n
    return 10**9


def variant(program: Path, m: mutate.Mutant, work: Path) -> Path:
    """The program with ``m`` applied, in ``work`` (copybooks are searched
    there first)."""
    _, _, include = _setup(program.stem)
    source = next(
        f
        for f in [
            program,
            *cobc._copybooks(program.read_text(errors="replace"), include),
        ]
        if Path(f).name == m.file
    )
    (work / m.file).write_text(
        mutate.apply(Path(source).read_text(errors="replace"), m)
    )
    if m.file != program.name:
        (work / program.name).write_text(program.read_text(errors="replace"))
    return work / program.name


def _keys(t: prove.Target, xs: list[dict[str, Any]]) -> dict[tuple[str, ...], Any]:
    """Each distinct run of ``xs``, with the first input that gives it."""
    keys: dict[tuple[str, ...], Any] = {}
    for x in xs:
        full = t.binding.complete(t.rule, x)
        if not t.rule.valid(full):
            continue
        try:
            keys.setdefault(tuple(t.interface.lines(full)), x)
        except ValueError:
            continue
    return keys


_WORK: dict[str, Any] = {}  # what each worker needs: set once per worker


def _start(name: str, sample: list[tuple[str, ...]], before: dict) -> None:
    _WORK.update(name=name, sample=sample, before=before)


def sort_sites(
    name: str, operators: dict[str, mutate.Operator] | None = None
) -> list[dict[str, Any]]:
    binding, program, include = _setup(name)
    base = prove.target(binding, program, include)
    xs = inputs(base)
    keys = _keys(base, xs)
    sample = random.Random(directed.DEV_SEED).sample(list(keys), min(SAMPLE, len(keys)))
    print(f"{name}: {len(keys)} distinct inputs, {len(sample)} sampled", flush=True)
    before = {}
    for k in sample:
        seen = base.interface.execute(base.build, list(k))
        before[k] = (seen.outputs, seen.abended, keys[k])
    reached = directed.reached(base, [keys[k] for k in sample])
    analysis = Analysis(program, include)
    units = analysis._model.units
    start = _procedure_start(program)
    rows: list[dict[str, Any]] = []
    todo: list[tuple[int, mutate.Mutant]] = []
    for m in sites(name, operators):
        row: dict[str, Any] = {"program": name, **m.to_json()}
        in_program = m.file == program.name
        if mutate.unobservable(analysis, m):
            row["status"] = "never runs"
        elif in_program and m.line >= start and not _reached(m, units, reached):
            row["status"] = "not reached"
        else:
            todo.append((len(rows), m))
        rows.append(row)
    with multiprocessing.get_context("fork").Pool(
        WORKERS, initializer=_start, initargs=(name, sample, before)
    ) as pool:
        for (i, m), found in zip(
            todo, pool.imap(_observe, [m for _, m in todo]), strict=True
        ):
            rows[i].update(found)
            print(f"{name:9} {m.operator:5} {m.line:4} {found['status']}", flush=True)
    return rows


def _reached(m: mutate.Mutant, units: list[Any], reached: set[int]) -> bool:
    """Whether a traced run executes the statement an edited line belongs to.
    A trace shows a statement on its first line only, so a line counts when
    the trace shows any line of the smallest statement holding it."""
    for line in range(m.line, m.end + 1):
        holding = [u for u in units if u.line_start <= line <= u.line_end]
        if not holding:
            if line in reached:
                return True
            continue
        inner = min(holding, key=lambda u: u.line_end - u.line_start)
        if reached & set(range(inner.line_start, inner.line_end + 1)):
            return True
    return False


def _observe(m: mutate.Mutant) -> dict[str, Any]:
    """Run the sampled inputs on the mutant until its rule outputs differ
    from the base's."""
    binding, program, include = _setup(_WORK["name"])
    before = _WORK["before"]
    abends = None
    with tempfile.TemporaryDirectory(prefix="a9_") as tmp:
        try:
            t = prove.target(
                binding, variant(program, m, Path(tmp)), [Path(tmp), *include]
            )
        except (RuntimeError, ValueError):
            return {"status": "does not compile"}
        for k in _WORK["sample"]:
            outputs, abended, x = before[k]
            s = t.interface.execute(t.build, list(k))
            if s.run.timed_out and not abended:  # a loop: every input may hang
                return {"status": "hangs", "input": {k2: str(v) for k2, v in x.items()}}
            if s.abended and not abended:
                abends = abends or {k2: str(v) for k2, v in x.items()}
                continue
            if not s.abended and not abended and s.outputs != outputs:
                return {
                    "status": "observable",
                    "input": {k2: str(v) for k2, v in x.items()},
                    "base": {k2: str(v) for k2, v in outputs.items()},
                    "mutant": {k2: str(v) for k2, v in s.outputs.items()},
                }
    if abends:
        return {"status": "abends only", "input": abends}
    return {"status": "same outputs"}


def _judged(o: prove.Observation) -> bool:
    return not o.abended and not o.rejected and bool(o.outputs)


def _input(o: prove.Observation) -> str:
    return json.dumps(prove._json(o.x), sort_keys=True)


def _failing(t: prove.Target, obs: list[prove.Observation], by: str) -> set[Any]:
    """Inputs (``by="input"``) or runs (``by="run"``) that break every
    reading of the rule."""
    return {
        _input(o) if by == "input" else tuple(o.lines)
        for o in obs
        if _judged(o) and t.rule.breaks_every_reading(o.x, o.outputs)
    }


def _varies(t: prove.Target, obs: list[prove.Observation]) -> bool:
    """Whether some pair of runs breaks an invariance of the rule: the same
    inputs but for an invariant one, and different outputs."""
    watched = t.rule.invariant_outputs or t.rule.outputs
    for var in t.rule.invariant_to:
        seen: dict[str, str] = {}
        for o in obs:
            if not _judged(o):
                continue
            rest = json.dumps(
                prove._json({k: v for k, v in o.x.items() if k != var}), sort_keys=True
            )
            out = json.dumps(prove._json({k: o.outputs.get(k) for k in watched}))
            if seen.setdefault(rest, out) != out:
                return True
    return False


def detected(
    name: str,
    program: Path,
    xs: list[dict[str, Any]] | None = None,
    bypass: bool = False,
    by: str = "input",
) -> prove.Check:
    """Detection on ``program``, a variant of a bound program, with the
    sweep's inputs (or ``xs``). Inputs on which the base already breaks every
    reading are left out, so a proven finding is one the variant adds. With
    ``bypass`` the base is the previous version, so a run that skips the
    governing paragraph the base reaches can prove a finding (A15).

    An invariance the base already breaks on ``xs`` is its own defect, so
    then the variant's invariance findings are dropped and only outcome
    findings can show what it adds (after A16, where LATEFEE1's carried
    over).

    A16 leaves out failing inputs one by one. A10 and A15 left out whole
    runs (``by="run"``): inputs that differ only in what the program does not
    read share a run, so one failing input dropped the rest with it."""
    binding, base_program, include = _setup(name)
    base = prove.target(binding, base_program, include)
    if xs is None:
        xs = sweep.inputs(
            base.rule, program.read_text(errors="replace"), binding.bound_inputs()
        )
    base_obs, _ = prove.observe(base.build, base.interface, base.rule, xs)
    failing = _failing(base, base_obs, by)
    t = prove.target(binding, program, [program.parent, *include])
    obs, _ = prove.observe(t.build, t.interface, t.rule, xs)
    kept = [
        o
        for o in obs
        if (_input(o) if by == "input" else tuple(o.lines)) not in failing
    ]
    check = prove.judge(t, kept, previous=base if bypass else None)
    if _varies(base, base_obs):
        check.findings = [f for f in check.findings if f.kind != "invariance"]
    return check


def _label_inputs(t: prove.Target, m: mutate.Mutant) -> list[dict[str, Any]]:
    source = t.program.read_text(errors="replace")
    xs = sweep.inputs(t.rule, source, t.binding.bound_inputs())
    return xs + random_inputs(t.rule, LABEL_RANDOM, zlib.crc32(m.id.encode()))


def _label(m: mutate.Mutant) -> dict[str, Any]:
    """The rulebook's label for one observable site (see :func:`label`)."""
    binding, program, include = _setup(_WORK["name"])
    with tempfile.TemporaryDirectory(prefix="a9_") as tmp:
        t = prove.target(binding, variant(program, m, Path(tmp)), [Path(tmp), *include])
        base = prove.target(binding, program, include)
        xs = _label_inputs(t, m)
        obs, _ = prove.observe(t.build, t.interface, t.rule, xs)
        base_obs, _ = prove.observe(base.build, base.interface, base.rule, xs)
    before = {tuple(o.lines): o for o in base_obs}
    every = some = 0
    for o in obs:
        b = before.get(tuple(o.lines))
        if not _judged(o) or b is None or not _judged(b):
            continue
        if t.rule.breaks_every_reading(o.x, o.outputs):
            every += not t.rule.breaks_every_reading(o.x, b.outputs)
        elif t.rule.broken(o.x, o.outputs):
            some += not t.rule.broken(o.x, b.outputs)
    if every:
        kind = "violating"
    elif some:
        kind = "depends on reading"
    else:
        kind = "conformant change"
    return {
        "label": kind,
        "label runs": len({tuple(o.lines) for o in obs}),
        "breaks every reading": every,
        "breaks some readings": some,
    }


def label(
    rows: list[dict[str, Any]], operators: dict[str, mutate.Operator] | None = None
) -> None:
    """Label every observable site from the rulebook alone, never running
    detection: **violating** when some input in its label set (the sweep's
    and :data:`LABEL_RANDOM` random inputs seeded by the mutant's id) breaks
    every reading on the mutant and not on the base; **depends on reading**
    when inputs break only some readings that way; else a **conformant
    change** (other outputs, all within the rule)."""
    for name in sorted({r["program"] for r in rows}):
        todo = [r for r in rows if r["program"] == name and r["status"] == "observable"]
        mutants = {m.id: m for m in sites(name, operators)}
        with multiprocessing.get_context("fork").Pool(
            WORKERS, initializer=_start, initargs=(name, [], {})
        ) as pool:
            for r, found in zip(
                todo, pool.imap(_label, [mutants[r["id"]] for r in todo]), strict=True
            ):
                r.update(found)
                print(
                    f"{name:9} {r['operator']:5} {r['line']:4} {found['label']}",
                    flush=True,
                )


def report(rows: list[dict[str, Any]]) -> str:
    statuses = [
        "observable",
        "hangs",
        "abends only",
        "same outputs",
        "not reached",
        "never runs",
        "does not compile",
    ]
    lines = [
        "# A9 third-party stratum",
        "",
        (
            "Generated by `python -m cobol_archaeologist.stratum`. A6 drift sites in the "
            "bound CardDemo programs, sorted before any is scored."
        ),
        "",
        "| Program | Sites | " + " | ".join(s.capitalize() for s in statuses) + " |",
        "| --- | --- | " + " | ".join("---" for _ in statuses) + " |",
    ]
    for name in sorted({r["program"] for r in rows}):
        mine = [r for r in rows if r["program"] == name]
        count = Counter(r["status"] for r in mine)
        lines.append(
            f"| {name} | {len(mine)} | "
            + " | ".join(str(count[s]) for s in statuses)
            + " |"
        )
    count = Counter(r["status"] for r in rows)
    lines.append(
        f"| **All** | **{len(rows)}** | "
        + " | ".join(f"**{count[s]}**" for s in statuses)
        + " |"
    )
    observable = [r for r in rows if r["status"] == "observable"]
    by_op = Counter(r["operator"] for r in observable)
    lines += [
        "",
        "Observable sites by operator: "
        + ", ".join(f"{op} {n}" for op, n in sorted(by_op.items()))
        + ".",
        "",
    ]
    labelled = [r for r in observable if "label" in r]
    if labelled:
        kinds = ["violating", "depends on reading", "conformant change"]
        lines += [
            "## Labels",
            "",
            (
                "Each observable site labelled by the rulebook on its label set (the "
                f"sweep's inputs and {LABEL_RANDOM:,} random ones seeded by the "
                "mutant's id). Detection is not run."
            ),
            "",
            "| Program | Observable | "
            + " | ".join(k.capitalize() for k in kinds)
            + " |",
            "| --- | --- | " + " | ".join("---" for _ in kinds) + " |",
        ]
        for name in sorted({r["program"] for r in labelled}):
            mine = Counter(r["label"] for r in labelled if r["program"] == name)
            total = sum(mine.values())
            lines.append(
                f"| {name} | {total} | "
                + " | ".join(str(mine[k]) for k in kinds)
                + " |"
            )
        lines += [
            "",
            "| Program | Operator | Line | Edit | Label |",
            "| --- | --- | --- | --- | --- |",
            *(
                f"| {r['program']} | {r['operator']} | {r['line']} | "
                f"`{' '.join(r['after'].split())[:60]}` | {r['label']} |"
                for r in labelled
            ),
            "",
        ]
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    OUT.mkdir(exist_ok=True)
    path = OUT / "sites.json"
    step = argv[0] if argv else "all"
    if step in ("all", "sites"):
        rows = [r for name in bound() for r in sort_sites(name)]
        path.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    rows = json.loads(path.read_text(encoding="utf-8"))
    if step in ("all", "label"):
        label(rows)
        path.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    (OUT / "results.md").write_text(report(rows), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
