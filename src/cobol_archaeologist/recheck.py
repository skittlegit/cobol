"""A13: the conformant-programs gate of A10, run again blind on a new seed.

A10 failed that gate on CardDemo CBTRN02C, where a blind session proved a
real defect that no earlier task knew. A13 runs the same gate again, with
nothing else changed but the cases:

- every bound program with no proven defect known at the freeze (A7, A8's
  T6BO05 and A10's CBTRN02C), unmodified;
- every A11 patched program, as patched. A11's gate showed each one meets
  its rule on its gate inputs; here a blind session tries to break it.

Every case must draw **no proven finding**: one would be a real defect not
known at the freeze (in an original or in a patch), and fails the gate as
it did in A10. The other A10 gates keep their A10 result.

Sessions are A10's in every respect (:data:`benchmark.TASK`, the server,
:data:`benchmark.RUNS` runs and :data:`benchmark.PER_PROGRAM` written
inputs per program, the command), with :data:`PER_SESSION` programs each.
A patched program's binding notes in the packet come from
``data/recheck/notes.json``: A11's name the patch.

    python -m cobol_archaeologist.recheck draw <freeze commit>
    python -m cobol_archaeologist.recheck score
    python -m cobol_archaeologist.recheck archive
"""

from __future__ import annotations

import gzip
import json
import math
import random
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

from cobol_archaeologist import benchmark, detect, directed, fix, prove

OUT = detect.ROOT / "data" / "recheck"
SESSIONS = detect.ROOT.parents[1] / "cobol-A13"  # outside the repository
PER_SESSION = 17
KNOWN = {
    **benchmark.defective(),
    "CBTRN02C": "A10: WS-TEMP-BAL one digit too small, found by a blind session",
}


AFTER_FREEZE = {"CBACT04C"}  # patched after A13 was frozen, so not a case


def cases() -> list[benchmark.Case]:
    """The originals with no known defect, then the patched programs."""
    originals = [
        benchmark.Case("base", p.stem) for p in detect.bindings() if p.stem not in KNOWN
    ]
    patched = [
        benchmark.Case("patched", p.stem)
        for p in fix.patches()
        if p.stem not in AFTER_FREEZE
    ]
    return [*originals, *patched]


def notes() -> dict[str, str]:
    return json.loads((OUT / "notes.json").read_text(encoding="utf-8"))["notes"]


def deal(all_cases: list[benchmark.Case], seed: int) -> list[list[benchmark.Case]]:
    """The cases shuffled by ``seed`` and dealt round-robin into sessions of
    at most :data:`PER_SESSION`. No program appears twice: the originals and
    the patched programs are different programs."""
    order = sorted(all_cases, key=lambda c: c.id)
    random.Random(seed).shuffle(order)
    n = math.ceil(len(order) / PER_SESSION)
    sessions: list[list[benchmark.Case]] = [order[i::n] for i in range(n)]
    for s in sessions:
        s.sort(key=lambda c: c.program)
    return sessions


def draw(commit: str) -> dict[str, Any]:
    seed = int(commit[:16], 16)
    all_cases = cases()
    assert len({c.program for c in all_cases}) == len(all_cases)
    out: dict[str, Any] = {
        "commit": commit,
        "seed": seed,
        "sessions": {},
        "left out": [],
    }
    for n, group in enumerate(deal(all_cases, seed), 1):
        name = benchmark.session_name(n)
        out["left out"] += benchmark.write_session(name, group, SESSIONS, notes())
        out["sessions"][name] = [c.id for c in group]
        print(f"{name}: {len(group)} programs", flush=True)
    out["cases"] = [c.to_json() for c in all_cases]
    return out


# ------------------------------------------------------------------ score


def collect() -> list[dict[str, Any]]:
    drawn = json.loads((OUT / "draw.json").read_text(encoding="utf-8"))
    session_of = {cid: s for s, ids in drawn["sessions"].items() for cid in ids}
    left_out = {r["id"] for r in drawn["left out"]}
    rows = []
    for c in drawn["cases"]:
        if c["id"] in left_out:
            continue
        name = session_of[c["id"]]
        with tempfile.TemporaryDirectory(prefix="a13c_") as tmp:
            rule = benchmark.target(benchmark.case_from_json(c), Path(tmp)).rule
        given = benchmark.session_inputs(name, c["program"], rule, SESSIONS)
        rows.append({**c, "session name": name, "session": given})
    return rows


def _finding(case: benchmark.Case, f: prove.Finding) -> dict[str, Any]:
    return {
        "inputs": prove._json(f.inputs),
        "outputs": prove._json(f.outputs),
        "kind": f.kind,
        "source": f.source,
        "dialect": f.dialect,
        "reproduces": benchmark._reproduces(case, f),
        "blind agrees": benchmark.blind_agrees(f),
    }


def score_case(row: dict[str, Any]) -> dict[str, Any]:
    """The sweep alone, and the sweep with the session's inputs."""
    case = benchmark.case_from_json(row)
    with tempfile.TemporaryDirectory(prefix="a13s_") as tmp:
        t = benchmark.target(case, Path(tmp))
        xs = benchmark.swept(t)
        mine = directed.valid_inputs(t.rule, row["session"]["inputs"])
        out: dict[str, Any] = {"claude inputs": len(mine)}
        for arm, inputs in (("sweep", xs), ("sweep+claude", xs + mine)):
            found = benchmark._proven(benchmark._detect(case, t, inputs))
            out[arm] = bool(found)
            if arm == "sweep+claude":
                out["findings"] = [_finding(case, f) for f in found]
    return out


def gate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    with_findings = [r["id"] for r in rows if r["findings"]]
    return {
        "cases": len(rows),
        "originals": sum(r["kind"] == "base" for r in rows),
        "patched": sum(r["kind"] == "patched" for r in rows),
        "with proven findings": with_findings,
        "pass": not with_findings,
    }


def reported(rows: list[dict[str, Any]]) -> dict[str, Any]:
    claims = Counter(
        (r["kind"], (r["session"]["claim"] or {}).get("claim", "none")) for r in rows
    )
    return {
        "claims": {f"{k} {c}": n for (k, c), n in sorted(claims.items())},
        "sweep alone finds": [r["id"] for r in rows if r["sweep"]],
        "inputs given": sum(len(r["session"]["inputs"]) for r in rows),
        "valid inputs": sum(r["claude inputs"] for r in rows),
        "cost (USD)": round(sum(cost(s) for s in sessions()), 2),
    }


def sessions() -> list[str]:
    drawn = json.loads((OUT / "draw.json").read_text(encoding="utf-8"))
    return sorted(drawn["sessions"])


def cost(name: str, root: Path | None = None) -> float:
    """The session's cost, from the result lines of its transcript and of
    any run the usage limit cut off (``cut<N>/``)."""
    private = (root or SESSIONS) / "private" / name
    total = 0.0
    for path in [private / "transcript.jsonl", *private.glob("cut*/transcript.jsonl")]:
        for line in path.read_text(encoding="utf-8").splitlines():
            if '"type":"result"' in line.replace(" ", ""):
                total += json.loads(line).get("total_cost_usd", 0.0)
    return total


def score() -> list[dict[str, Any]]:
    rows = collect()
    for r, found in benchmark._pool(score_case, rows):
        r.update(found)
        print(f"{r['id']:40} sweep {r['sweep']:d} sweep+claude {r['sweep+claude']:d}")
    return rows


def report(rows: list[dict[str, Any]], g: dict[str, Any], rep: dict[str, Any]) -> str:
    out = ["# A13: conformant programs, second blind round", ""]
    out += [
        (
            f"**Gate:** no proven finding on {g['cases']} programs with no known "
            f"defect ({g['originals']} unmodified, {g['patched']} patched in A11). "
            f"**Pass:** {g['pass']}."
        ),
        "",
    ]
    if g["with proven findings"]:
        out += ["Programs with proven findings:", ""]
        out += [f"- {cid}" for cid in g["with proven findings"]]
        out.append("")
    out += ["## Reported, not gated", ""]
    out += [f"- **{k}:** {json.dumps(v, default=str)}" for k, v in rep.items()]
    out += ["", "## Programs", ""]
    out += ["| Case | Session | Claim | Inputs | Sweep | Sweep + Claude |"]
    out += ["| --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        claim = (r["session"]["claim"] or {}).get("claim", "none")
        out.append(
            f"| {r['id']} | {r['session name']} | {claim} | {r['claude inputs']} "
            f"| {r['sweep']} | {r['sweep+claude']} |"
        )
    return "\n".join(out) + "\n"


def archive(
    names: list[str] | None = None, out: Path | None = None, root: Path | None = None
) -> None:
    """What each session wrote, and its ledger, manifest and transcript,
    into ``<out>/sessions`` (``data/recheck`` by default)."""
    out, root = out or OUT, root or SESSIONS
    for name in sessions() if names is None else names:
        dest = out / "sessions" / name
        dest.mkdir(parents=True, exist_ok=True)
        folder, private = root / name, root / "private" / name
        for sub in ("claims", "inputs", "notes"):
            if (folder / sub).exists():
                shutil.copytree(folder / sub, dest / sub, dirs_exist_ok=True)
        if (folder / "DONE.md").exists():
            shutil.copy(folder / "DONE.md", dest / "DONE.md")
        for file in ("ledger.jsonl", "manifest.json"):
            if (private / file).exists():
                shutil.copy(private / file, dest / file)
        transcript = private / "transcript.jsonl"
        if transcript.exists():
            with gzip.open(dest / "transcript.jsonl.gz", "wb") as gz:
                gz.write(transcript.read_bytes())
        for cut in sorted(private.glob("cut*")):  # runs the usage limit cut off
            shutil.copytree(cut, dest / cut.name, dirs_exist_ok=True)
            if (dest / cut.name / "transcript.jsonl").exists():
                raw = dest / cut.name / "transcript.jsonl"
                with gzip.open(raw.with_suffix(".jsonl.gz"), "wb") as gz:
                    gz.write(raw.read_bytes())
                raw.unlink()


def main(argv: list[str]) -> int:
    OUT.mkdir(exist_ok=True)
    step = argv[0] if argv else ""
    if step == "draw" and len(argv) == 2:
        (OUT / "draw.json").write_text(json.dumps(draw(argv[1]), indent=1) + "\n")
        return 0
    if step == "score":
        rows = score()
        g, rep = gate(rows), reported(rows)
        (OUT / "scores.json").write_text(
            json.dumps(
                {"gate": g, "reported": rep, "rows": rows}, indent=1, default=str
            )
            + "\n"
        )
        (OUT / "results.md").write_text(report(rows, g, rep))
        print(json.dumps(g, indent=1))
        return 0
    if step == "archive":
        archive()
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
