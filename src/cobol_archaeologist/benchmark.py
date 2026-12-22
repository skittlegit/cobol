"""A10: the blind benchmark, run once on the test seed.

**Population** (:func:`population`), fixed before the freeze:

- ``drift``: every A6 drift mutant of every conformant bound seed program
  and the copybooks it copies, except the 210 dev mutants of A8. Conformant
  means no proven finding in A7 and none found since (T6BO05, in A8). There
  are too few sites to sample, so every one is used.
- ``benign``: :data:`BENIGN` A6 benign edits of the same programs, drawn with
  the test seed.
- ``stratum``: A9's 42 labelled CardDemo sites (18 violating, 24 conformant
  changes).
- ``event``: every instance of an A6 real RBI change event in a bound
  program.
- ``base``: every bound program, unmodified.

**Labels** come from the rulebook alone (:func:`label`). A mutant is:

- *violating* when an input in its label set breaks every reading of the
  rule on it and not on its base;
- *depends on reading* when inputs break only some readings that way;
- a *conformant change* when outputs differ but stay within the rule;
- *abends only* when the only difference is a run that abends;
- *equivalent* when no output differs.

The label set is the sweep's inputs, Claude's (A8's for the base program,
then the A10 session's) and :data:`LABEL_RANDOM` random inputs seeded by the
mutant's id.

**Sessions** (:func:`deal`, :func:`write_session`): the cases are shuffled
with the test seed and dealt into sessions. A session holds at most one
variant of any program, so it can never compare a mutant with its base.
Each session is one offline Claude run (:data:`COMMAND`). It has the file
tools inside its folder and the two tools of :mod:`server`, and nothing
else. For each program it first writes a read-only claim, which unlocks
the program's tools, then writes inputs.

**Scoring** (:func:`score`) evaluates every gate in ``docs/plan.md`` once.
The detector's arm is the sweep plus every input the session ran or wrote
for the program. The other arm is the sweep plus as many random inputs,
seeded by the case id.

    python -m cobol_archaeologist.benchmark label | dev
    python -m cobol_archaeologist.benchmark draw <freeze commit>
    python -m cobol_archaeologist.benchmark score
"""

from __future__ import annotations

import functools
import json
import multiprocessing
import random
import sys
import tempfile
import zlib
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cobol_archaeologist import (
    blind,
    cobc,
    detect,
    directed,
    mutate,
    prove,
    stratum,
    sweep,
)
from cobol_archaeologist.bind import Binding
from cobol_archaeologist.feasibility import random_inputs
from cobol_archaeologist.packs import rule as get_rule
from cobol_archaeologist.packs import rulebook
from cobol_archaeologist.rules import Rule
from cobol_archaeologist.stats import exact_binomial_interval, mcnemar_exact

OUT = detect.ROOT / "data" / "benchmark"
SESSIONS = detect.ROOT.parents[1] / "cobol-A10"  # outside the repository
PRIVATE = SESSIONS / "private"  # what the sessions must not see
BENIGN = 100
LABEL_RANDOM = 2000
WORKERS = 12
RUNS = 30  # distinct inputs a session may run per program through its tools
PER_PROGRAM = directed.PER_PROGRAM  # inputs it may write per program
REPLAYS = 3
FOUND_SINCE = {"T6BO05": "A8: Claude's inputs prove the 11-15% gap"}
CLASS = {
    "ROR": "D5",
    "THRU": "D5",
    "CR": "D1",
    "AOR": "D1",
    "SDL": "D2",
    "NEG": "D2",
    "LOR": "D2",
    "VTE": "D4",
    "FLAG": "D6",
}
CLASS_GATED = 30
COMMAND = (
    'claude -p "Read TASK.md and do what it says." --restricted '
    "--strict-mcp-config --mcp-config ../private/{session}/mcp.json "
    '--tools "Read,Write,Edit,Glob,Grep" --disallowedTools "WebFetch,WebSearch" '
    '--allowedTools "mcp__bench__run,mcp__bench__prove" '
    "--permission-mode acceptEdits --model opus --effort high "
    "--output-format stream-json --verbose"
)
PYTHON = "$HOME/.cache/cobol-archaeologist/main-venv/bin/python"


# ------------------------------------------------------------- population


@dataclass(frozen=True)
class Case:
    kind: str  # drift, benign, stratum, event, base
    program: str  # the bound program it is a variant of
    mutant: mutate.Mutant | None = None

    @property
    def id(self) -> str:
        return f"{self.kind}:{self.program}:{self.mutant.id if self.mutant else '-'}"

    def to_json(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "kind": self.kind,
            "program": self.program,
            "mutant": self.mutant.to_json() if self.mutant else None,
        }


def case_from_json(row: dict[str, Any]) -> Case:
    m = row["mutant"]
    mutant = None
    if m:
        mutant = mutate.Mutant(
            m["operator"],
            m["file"],
            m["line"],
            m["end"],
            m["before"],
            m["after"],
            m["note"],
        )
    return Case(row["kind"], row["program"], mutant)


def defective() -> dict[str, str]:
    """Bound programs with a proven real defect, and where it was found."""
    results = json.loads((detect.OUT / "results.json").read_text(encoding="utf-8"))
    found = {
        r["program"].rsplit("/", 1)[-1].removesuffix(".cbl"): "A7 detection"
        for r in results
        if any(f["proven"] for f in r["findings"])
    }
    return {**found, **FOUND_SINCE}


def conformant() -> list[str]:
    bad = defective()
    return [
        p.stem
        for p in detect.bindings()
        if Binding.load(p).corpus is None and p.stem not in bad
    ]


def _files(name: str) -> list[Path]:
    program = detect.program_of(name)
    return [
        program,
        *cobc._copybooks(program.read_text(), [program.parent, detect.SEED]),
    ]


def dev_ids() -> set[str]:
    rows = json.loads((directed.OUT / "compare.json").read_text(encoding="utf-8"))
    return {r["id"] for r in rows}


@functools.cache
def drift_cases() -> tuple[Case, ...]:
    dev = dev_ids()
    return tuple(
        Case("drift", name, m)
        for name in conformant()
        for f in _files(name)
        for m in mutate.mutants(mutate.Source.read(f), mutate.DRIFT)
        if m.id not in dev
    )


@functools.cache
def benign_sites() -> tuple[Case, ...]:
    return tuple(
        Case("benign", name, m)
        for name in conformant()
        for f in _files(name)
        for m in mutate.mutants(mutate.Source.read(f), mutate.BENIGN)
    )


def stratum_cases() -> list[Case]:
    rows = json.loads((stratum.OUT / "sites.json").read_text(encoding="utf-8"))
    by_id = {name: {m.id: m for m in stratum.sites(name)} for name in stratum.bound()}
    return [
        Case("stratum", r["program"], by_id[r["program"]][r["id"]])
        for r in rows
        if r.get("label") in ("violating", "conformant change")
    ]


def event_cases() -> list[Case]:
    out = []
    for p in detect.bindings():
        binding = Binding.load(p)
        if binding.corpus:
            continue
        for ev in mutate.EVENTS:
            if ev.rule == binding.rule:
                for f in _files(p.stem):
                    src = mutate.Source.read(f)
                    out += [Case("event", p.stem, m) for m in mutate.event(src, ev)]
    return out


def base_cases() -> list[Case]:
    return [Case("base", p.stem) for p in detect.bindings()]


def population(seed: int) -> list[Case]:
    """Every case of the test, with the benign edits drawn by ``seed``."""
    benign = sorted(benign_sites(), key=lambda c: c.id)
    sample = random.Random(seed).sample(benign, BENIGN)
    return [*drift_cases(), *sample, *stratum_cases(), *event_cases(), *base_cases()]


# ---------------------------------------------------------------- variants


def materialise(case: Case, work: Path) -> tuple[Path, list[Path]]:
    """The case's program, with what it copies searched for in ``work``
    first: (program, include)."""
    binding = Binding.load(detect.BINDINGS / f"{case.program}.json")
    if binding.corpus:
        _, program, include = stratum._setup(case.program)
        if case.mutant is None:
            return program, include
        return stratum.variant(program, case.mutant, work), [work, *include]
    if case.mutant is None:
        program = detect.program_of(case.program)
        return program, [program.parent, detect.SEED]
    return directed._variant(case.program, case.mutant, work)


def target(case: Case, work: Path) -> prove.Target:
    """The case compiled; RuntimeError if it does not compile. A ``patched``
    case (A13) is the program with its A11 patch; a ``planted`` case (A14) is
    the user's copy of a kit program."""
    if case.kind == "planted":
        from cobol_archaeologist import planted  # planted imports this module

        return planted.target(case.program, work)
    if case.kind == "patched":
        from cobol_archaeologist import fix  # fix imports this module

        patch = json.loads((fix.OUT / f"{case.program}.json").read_text("utf-8"))
        return fix.patched(case.program, patch, work)
    binding = Binding.load(detect.BINDINGS / f"{case.program}.json")
    work.mkdir(parents=True, exist_ok=True)
    program, include = materialise(case, work)
    return prove.target(binding, program, include)


def swept(t: prove.Target) -> list[dict[str, Any]]:
    source = t.program.read_text(errors="replace")
    return sweep.inputs(t.rule, source, t.binding.bound_inputs())


def rule_of(program: str) -> Rule:
    binding = Binding.load(detect.BINDINGS / f"{program}.json")
    return get_rule(binding.rule, binding.effective, binding.pack)


# ------------------------------------------------------------------ labels


def _judged(o: prove.Observation) -> bool:
    return not o.abended and not o.rejected and bool(o.outputs)


def label(case: Case, extra: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """The rulebook's label for a mutant case (see the module docstring)."""
    assert case.mutant is not None
    with tempfile.TemporaryDirectory(prefix="a10_") as tmp:
        try:
            t = target(case, Path(tmp) / "case")
        except (RuntimeError, ValueError):
            return {"label": "does not compile"}
        base = target(Case("base", case.program), Path(tmp) / "base")
        xs = [
            *swept(t),
            *directed.claude_inputs(case.program, t.rule),
            *(extra or []),
            *random_inputs(t.rule, LABEL_RANDOM, zlib.crc32(case.mutant.id.encode())),
        ]
        obs, _ = prove.observe(t.build, t.interface, t.rule, xs)
        base_obs, _ = prove.observe(base.build, base.interface, base.rule, xs)
    before = {tuple(o.lines): o for o in base_obs}
    every = some = differ = abends = 0
    for o in obs:
        b = before.get(tuple(o.lines))
        if b is None:
            continue
        abends += o.abended and not b.abended
        if not _judged(o) or not _judged(b):
            continue
        differ += o.outputs != b.outputs
        if t.rule.breaks_every_reading(o.x, o.outputs):
            every += not t.rule.breaks_every_reading(o.x, b.outputs)
        elif t.rule.broken(o.x, o.outputs):
            some += not t.rule.broken(o.x, b.outputs)
    if every:
        kind = "violating"
    elif some:
        kind = "depends on reading"
    elif differ:
        kind = "conformant change"
    elif abends:
        kind = "abends only"
    else:
        kind = "equivalent"
    return {
        "label": kind,
        "label runs": len({tuple(o.lines) for o in obs}),
        "breaks every reading": every,
        "breaks some readings": some,
    }


def _pool(
    fn: Callable[[dict[str, Any]], dict[str, Any]], rows: list[dict[str, Any]]
) -> Iterator[tuple[dict[str, Any], dict[str, Any]]]:
    with multiprocessing.get_context("fork").Pool(WORKERS) as pool:
        yield from zip(rows, pool.imap(fn, rows), strict=True)


def _label_row(row: dict[str, Any]) -> dict[str, Any]:
    return label(case_from_json(row))


# ---------------------------------------------------------------- sessions


TASK = f"""# Test COBOL programs against the rules they implement

Each folder in `programs/` holds one COBOL program that implements a rule
about credit cards or KYC, as written by an Indian bank. Some programs are
right; some may have drifted from their rule. Next to each program:

- `binding.json`: how the rule's inputs become what the program reads, and
  how what it prints becomes the rule's outputs. Rule inputs the binding
  does not use are facts about the world the program does not see; they
  still count when a run is judged.
- `sweep.json`: what a mechanical sweep already tries: the rule's interface,
  the values it uses for each input, and the statements (source line
  numbers) that none of its runs execute.
- The source, its copybooks and any program it calls.

`rules.py` (in this folder) is the rulebook every run is judged by: each
rule's `readings` say what an output must be for given inputs, `valid` says
which inputs can happen at all, and `marks` are the rule's own thresholds.
A run is a finding only if its outputs break every reading.

**For each program, in this order:**

1. **Claim, before running anything.** Read the program against its rule
   and write `claims/<PROGRAM>.json`:
   `{{"claim": "breaks" | "conforms" | "unsure", "lines": [source line
   numbers you suspect, or []], "why": "one or two sentences"}}`.
   The program's tools stay locked until its claim exists, and only the
   first claim counts: do not change it later.
2. **Test.** Two tools run the program under GnuCOBOL:
   - `run(program, inputs)`: what it prints for each input, as the rule's
     outputs, and the source lines each run executed.
   - `prove(program, inputs)`: the findings the rulebook proves from those
     runs.
   Each input is a JSON object giving a value for every input of the
   program's rule (`interface` in `sweep.json`). Write dates as
   `"YYYY-MM-DD"`, amounts and percentages as strings such as `"10.50"`,
   booleans as `true`/`false`, enums as one of the listed values. Inputs
   must be valid for the rule and fit the program's fields. You may run at
   most {RUNS} distinct inputs per program across both tools; the tools say
   how many remain.
3. **Inputs.** Write `inputs/<PROGRAM>.json`: a JSON list of at most
   {PER_PROGRAM} inputs most likely to show the program breaking its rule,
   or to run statements the sweep never runs.

Every input you run or write is kept and judged with the sweep's. Look for
values between a program's threshold and the rule's, for ranges the program
cannot represent at the marks, for combinations the sweep does not pair,
and for branches no sweep input enters. Put any notes in
`notes/<PROGRAM>.md`.

Work only from the files here and the two tools. Do every program. When all
are done, write `DONE.md` listing each program, its claim, and how many
inputs you ran and wrote for it.
"""


def deal(cases: list[Case], seed: int) -> list[list[Case]]:
    """Cases into as few sessions as allow at most one variant of a program
    in each, the sessions kept even in size, all orders drawn by ``seed``."""
    rng = random.Random(seed)
    by_program: dict[str, list[Case]] = defaultdict(list)
    for c in sorted(cases, key=lambda c: c.id):
        by_program[c.program].append(c)
    n = max(len(v) for v in by_program.values())
    sessions: list[list[Case]] = [[] for _ in range(n)]
    for program in sorted(by_program, key=lambda p: (-len(by_program[p]), p)):
        group = by_program[program]
        rng.shuffle(group)
        order = sorted(range(n), key=lambda i: (len(sessions[i]), rng.random()))
        for i, c in zip(order, group, strict=False):
            sessions[i].append(c)
    for s in sessions:
        s.sort(key=lambda c: c.program)
    return sessions


def session_name(n: int) -> str:
    return f"s{n:02d}"


def write_session(
    name: str,
    cases: list[Case],
    root: Path | None = None,
    notes: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """A session's folder (what it sees) and its private manifest (what its
    server reads), under ``root``; returns the cases that do not compile,
    left out. ``notes`` replace a program's binding notes in the folder."""
    root = root or SESSIONS
    folder, private = root / name, root / "private" / name
    for sub in ("programs", "claims", "inputs", "notes"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    private.mkdir(parents=True, exist_ok=True)
    (folder / "rules.py").write_text(rulebook(), encoding="utf-8")
    (folder / "TASK.md").write_text(TASK, encoding="utf-8")
    manifest: dict[str, Any] = {"session": name, "folder": str(folder), "programs": {}}
    left_out = []
    for case in cases:
        work = private / "work" / case.program
        try:
            t = target(case, work)
        except (RuntimeError, ValueError) as exc:
            left_out.append({**case.to_json(), "why": str(exc)[:300]})
            continue
        binding = detect.BINDINGS / f"{case.program}.json"
        if case.kind in ("patched", "planted"):
            binding = work / "binding.json"  # written by fix.patched or planted
        if notes and case.program in notes:
            data = json.loads(binding.read_text(encoding="utf-8"))
            data["notes"] = notes[case.program]
            binding = work / "packet-binding.json"
            binding.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        directed.write_program(folder / "programs" / case.program, binding, t, swept(t))
        manifest["programs"][case.program] = {**case.to_json(), "work": str(work)}
    (private / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    command = (
        f"cd {detect.ROOT} && exec {PYTHON} -m cobol_archaeologist.server {private}"
    )
    server = {"command": "wsl", "args": ["-d", "Ubuntu", "--", "bash", "-c", command]}
    (private / "mcp.json").write_text(
        json.dumps({"mcpServers": {"bench": server}}, indent=1) + "\n"
    )
    return left_out


def dev_session(n: int = 4) -> list[Case]:
    """A dev session from A8's dev mutants, one per program, drawn with the
    dev seed: for trying the server and the task, never scored."""
    rows = json.loads((directed.OUT / "compare.json").read_text(encoding="utf-8"))
    rng = random.Random(directed.DEV_SEED)
    rng.shuffle(rows)
    cases: dict[str, Case] = {}
    for r in rows:
        if "skipped" not in r and r["program"] not in cases:
            cases[r["program"]] = case_from_json(
                {"kind": "drift", "program": r["program"], "mutant": r}
            )
    return list(cases.values())[:n]


def draw(commit: str) -> dict[str, Any]:
    """The test draw: the seed from the freeze commit, the cases, the
    sessions."""
    seed = int(commit[:16], 16)
    cases = population(seed)
    sessions = deal(cases, seed)
    out: dict[str, Any] = {
        "commit": commit,
        "seed": seed,
        "sessions": {},
        "left out": [],
    }
    for n, group in enumerate(sessions, 1):
        name = session_name(n)
        out["left out"] += write_session(name, group)
        out["sessions"][name] = [c.id for c in group]
        print(f"{name}: {len(group)} programs", flush=True)
    out["cases"] = [c.to_json() for c in cases]
    return out


# ----------------------------------------------------------------- collect


def ledger(name: str, root: Path | None = None) -> list[dict[str, Any]]:
    path = (root or SESSIONS) / "private" / name / "ledger.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def session_inputs(
    name: str, program: str, rule: Rule, root: Path | None = None
) -> dict[str, Any]:
    """What a session gave for ``program``: its first claim, then the inputs
    it ran through the tools and those it wrote, each once, in order."""
    entries = [e for e in ledger(name, root) if e.get("program") == program]
    claim = next((e["claim"] for e in entries if e["event"] == "claim"), None)
    ran = [row for e in entries if e["event"] == "call" for row in e["accepted"]]
    path = (root or SESSIONS) / name / "inputs" / f"{program}.json"
    try:
        written = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        written = []
    written = written[:PER_PROGRAM] if isinstance(written, list) else []
    seen: set[str] = set()
    rows = []
    for row in [*ran, *written]:
        key = json.dumps(row, sort_keys=True)
        if key not in seen:
            seen.add(key)
            rows.append(row)
    return {
        "claim": claim,
        "ran": len(ran),
        "wrote": len(written),
        "inputs": rows,
        "valid": len(directed.valid_inputs(rule, rows)),
    }


# ------------------------------------------------------------------- score


def _proven(check: prove.Check) -> list[prove.Finding]:
    return [f for f in check.findings if f.proven]


def _detect(case: Case, t: prove.Target, xs: list[dict[str, Any]]) -> prove.Check:
    if case.kind == "stratum":
        return stratum.detected(case.program, t.program, xs)
    obs, _ = prove.observe(t.build, t.interface, t.rule, xs)
    return prove.judge(t, obs)


def _reproduces(case: Case, f: prove.Finding) -> bool:
    """The finding's run, rebuilt in a fresh directory each time, prints the
    same outputs :data:`REPLAYS` times."""
    for _ in range(REPLAYS):
        with tempfile.TemporaryDirectory(prefix="a10r_") as tmp:
            t = target(case, Path(tmp))
            seen = t.interface.execute(t.build, f.lines, f.clock)
            if seen.abended or seen.outputs != f.outputs:
                return False
    return True


_THEIRS: dict[str, list[Rule]] = {}


def _theirs() -> dict[str, list[Rule]]:
    if not _THEIRS:
        a3 = detect.ROOT / "data" / "blind" / "A3"
        _THEIRS.update(blind.load(a3 / "session1" / "blind_rules.py"))
        _THEIRS.update(blind.load(a3 / "session2" / "blind_rules.py"))
    return _THEIRS


def blind_agrees(f: prove.Finding) -> bool:
    """The A3 blind rulebook, in force on the same date, also breaks every
    reading on the finding (or, for an invariance finding, also asks for
    invariance)."""
    versions = _theirs().get(f.rule)
    their = blind._in_force(versions, f.effective) if versions else None
    if their is None:
        return False
    if f.kind == "invariance":
        return bool(their.invariant_to)
    return blind._verdict(their, f.inputs, f.outputs)[0]


def score_case(row: dict[str, Any]) -> dict[str, Any]:
    """Both arms on one case, its final label and its findings' checks."""
    case = case_from_json(row)
    with tempfile.TemporaryDirectory(prefix="a10s_") as tmp:
        t = target(case, Path(tmp))
        xs = swept(t)
        mine = directed.valid_inputs(t.rule, row["session"]["inputs"])
        padding = random_inputs(t.rule, len(mine), zlib.crc32(case.id.encode()))
        out: dict[str, Any] = {"claude inputs": len(mine)}
        for arm, inputs in (
            ("sweep+claude", xs + mine),
            ("sweep+random", xs + padding),
        ):
            found = _proven(_detect(case, t, inputs))
            out[arm] = bool(found)
            if arm == "sweep+claude":
                out["findings"] = [
                    {
                        "inputs": prove._json(f.inputs),
                        "outputs": prove._json(f.outputs),
                        "kind": f.kind,
                        "source": f.source,
                        "dialect": f.dialect,
                        "reproduces": _reproduces(case, f),
                        "blind agrees": blind_agrees(f),
                    }
                    for f in found
                ]
    if case.mutant is not None and case.kind != "benign":
        out.update(label(case, mine))
    return out


def gates(rows: list[dict[str, Any]], bad: dict[str, str]) -> dict[str, Any]:
    """Every gate of ``docs/plan.md``, from the scored rows; ``bad`` are the
    programs with a known real defect."""

    def found(r: dict[str, Any]) -> bool:
        return bool(r["findings"])

    def rate(k: int, n: int) -> float | None:
        return k / n if n else None

    findings = [f for r in rows for f in r["findings"]]
    drift = [r for r in rows if r["kind"] == "drift"]
    violating = [r for r in drift if r["label"] == "violating"]
    hit = sum(r["sweep+claude"] for r in violating)
    lower, upper = (
        exact_binomial_interval(hit, len(violating)) if violating else (0.0, 0.0)
    )
    only_claude = sum(r["sweep+claude"] and not r["sweep+random"] for r in violating)
    only_random = sum(r["sweep+random"] and not r["sweep+claude"] for r in violating)
    p = mcnemar_exact(only_claude, only_random)
    per_class: dict[str, Any] = {}
    for cls in sorted(set(CLASS.values())):
        members = [r for r in violating if CLASS[r["mutant"]["operator"]] == cls]
        k = sum(r["sweep+claude"] for r in members)
        per_class[cls] = {
            "violating": len(members),
            "found": k,
            "recall": rate(k, len(members)),
            "interval": exact_binomial_interval(k, len(members)) if members else None,
            "gated": len(members) >= CLASS_GATED,
        }
    benign = [r for r in rows if r["kind"] == "benign"]
    bases = [r for r in rows if r["kind"] == "base"]
    unexplained = [r["program"] for r in bases if found(r) and r["program"] not in bad]
    mutants = [r for r in rows if r["kind"] in ("drift", "event", "stratum")]
    false_alarms = [r["id"] for r in mutants if r["label"] != "violating" and found(r)]
    strat = [r for r in rows if r["kind"] == "stratum"]
    strat_v = [r for r in strat if r["label"] == "violating"]
    strat_hit = sum(r["sweep+claude"] for r in strat_v)
    strat_false = [r["id"] for r in strat if r["label"] != "violating" and found(r)]
    recall = rate(hit, len(violating))
    strat_recall = rate(strat_hit, len(strat_v))
    out: dict[str, Any] = {
        "reproduce": {
            "findings": len(findings),
            "reproduce": sum(f["reproduces"] for f in findings),
            "pass": all(f["reproduces"] for f in findings),
        },
        "benign": {
            "edits": len(benign),
            "with findings": [r["id"] for r in benign if found(r)],
            "pass": len(benign) >= BENIGN and not any(found(r) for r in benign),
        },
        "conformant programs": {"unexplained": unexplained, "pass": not unexplained},
        "non-violating mutants": {
            "with findings": false_alarms,
            "pass": not false_alarms,
        },
        "recall": {
            "violating": len(violating),
            "found": hit,
            "recall": recall,
            "interval": [lower, upper],
            "pass": recall is not None and recall >= 0.80 and lower >= 0.70,
        },
        "per class": {
            "classes": per_class,
            "pass": all(c["recall"] >= 0.70 for c in per_class.values() if c["gated"]),
        },
        "mcnemar": {
            "only sweep+claude": only_claude,
            "only sweep+random": only_random,
            "p": p,
            "pass": p < 0.05 and only_claude > only_random,
        },
        "stratum": {
            "violating": len(strat_v),
            "found": strat_hit,
            "recall": strat_recall,
            "unexplained": strat_false,
            "pass": strat_recall is not None
            and strat_recall >= 0.60
            and not strat_false,
        },
        "secondary or disputed rules": {
            "proven": sum(
                f["source"] != "primary" or not f["blind agrees"] for f in findings
            ),
            "pass": all(
                f["source"] == "primary" and f["blind agrees"] for f in findings
            ),
        },
    }
    out["all pass"] = all(g["pass"] for g in out.values())
    return out


def reported(rows: list[dict[str, Any]], bad: dict[str, str]) -> dict[str, Any]:
    """What ``docs/plan.md`` reports without gating."""
    claims: Counter[tuple[str, str]] = Counter()
    lines_agree = lines_total = 0
    for r in rows:
        claim = r["session"]["claim"] or {}
        if r["kind"] == "base":
            truth = "known defect" if r["program"] in bad else "no known defect"
        elif r["kind"] == "benign":
            truth = "benign edit"
        else:
            truth = r["label"]
        claims[(str(claim.get("claim")), truth)] += 1
        if r.get("label") == "violating" and claim.get("claim") == "breaks":
            m = r["mutant"]
            lines_total += 1
            lines = {n for n in claim.get("lines", []) if isinstance(n, int)}
            lines_agree += bool(lines & set(range(m["line"], m["end"] + 1)))
    drift = [r for r in rows if r["kind"] == "drift"]
    observable = [
        r for r in drift if r["label"] not in ("equivalent", "does not compile")
    ]
    return {
        "claims (claim / label)": {
            f"{a} / {b}": n for (a, b), n in sorted(claims.items())
        },
        "line agreement (violating, claimed breaks)": [lines_agree, lines_total],
        "recall on observable drift": [
            sum(r["sweep+claude"] for r in observable),
            len(observable),
        ],
        "recall on all drift": [sum(r["sweep+claude"] for r in drift), len(drift)],
        "drift labels": dict(Counter(r["label"] for r in drift)),
        "events": [
            {
                "id": r["id"],
                "note": r["mutant"]["note"],
                "label": r["label"],
                "flagged": r["sweep+claude"],
            }
            for r in rows
            if r["kind"] == "event"
        ],
        "dialect-sensitive findings": sum(
            f["dialect"] not in (None, "breaks") for r in rows for f in r["findings"]
        ),
    }


def collect() -> list[dict[str, Any]]:
    drawn = json.loads((OUT / "draw.json").read_text(encoding="utf-8"))
    session_of = {cid: s for s, ids in drawn["sessions"].items() for cid in ids}
    left_out = {r["id"] for r in drawn["left out"]}
    rows = []
    for c in drawn["cases"]:
        if c["id"] in left_out:
            continue
        name = session_of[c["id"]]
        given = session_inputs(name, c["program"], rule_of(c["program"]))
        rows.append({**c, "session name": name, "session": given})
    return rows


def score() -> list[dict[str, Any]]:
    rows = collect()
    for r, found in _pool(score_case, rows):
        r.update(found)
        print(
            f"{r['id']:60} {r.get('label', '-'):20} {r['sweep+claude']:d}", flush=True
        )
    return rows


def report(rows: list[dict[str, Any]], g: dict[str, Any], rep: dict[str, Any]) -> str:
    out = ["# A10: blind benchmark", ""]
    out += ["| Gate | Result | Pass |", "| --- | --- | --- |"]
    for name, gate in g.items():
        if name == "all pass":
            continue
        shown = {k: v for k, v in gate.items() if k not in ("pass", "classes")}
        out.append(f"| {name} | {json.dumps(shown, default=str)} | {gate['pass']} |")
    out += ["", f"**All gates pass:** {g['all pass']}", "", "## Per class", ""]
    out += ["| Class | Violating | Found | Recall | 95% interval | Gated |"]
    out += ["| --- | --- | --- | --- | --- | --- |"]
    for cls, c in g["per class"]["classes"].items():
        rec = "-" if c["recall"] is None else f"{c['recall']:.2f}"
        iv = (
            "-"
            if c["interval"] is None
            else f"{c['interval'][0]:.2f}-{c['interval'][1]:.2f}"
        )
        out.append(
            f"| {cls} | {c['violating']} | {c['found']} | {rec} | {iv} | {c['gated']} |"
        )
    out += ["", "## Reported, not gated", ""]
    out += [f"- **{k}:** {json.dumps(v, default=str)}" for k, v in rep.items()]
    out += ["", "## Cases", ""]
    out += [f"- {k}: {n}" for k, n in sorted(Counter(r["kind"] for r in rows).items())]
    return "\n".join(out) + "\n"


def main(argv: list[str]) -> int:
    OUT.mkdir(exist_ok=True)
    step = argv[0] if argv else ""
    if step == "label":
        rows = [c.to_json() for c in [*drift_cases(), *event_cases()]]
        for r, found in _pool(_label_row, rows):
            r.update(found)
            print(f"{r['id']:60} {found['label']}", flush=True)
        (OUT / "labels.json").write_text(json.dumps(rows, indent=1) + "\n")
        return 0
    if step == "dev":
        print(write_session("dev", dev_session()))
        return 0
    if step == "draw" and len(argv) == 2:
        (OUT / "draw.json").write_text(json.dumps(draw(argv[1]), indent=1) + "\n")
        return 0
    if step == "score":
        rows = score()
        bad = defective()
        g, rep = gates(rows, bad), reported(rows, bad)
        (OUT / "scores.json").write_text(
            json.dumps(
                {"gates": g, "reported": rep, "rows": rows}, indent=1, default=str
            )
            + "\n"
        )
        (OUT / "results.md").write_text(report(rows, g, rep))
        print(json.dumps(g, indent=1, default=str))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
