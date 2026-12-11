"""A16: planted drift in programs that already have a real defect.

A10 planted drift only in programs with no known defect. A15 found why the
others are hard: detection must leave out the inputs on which the original
already breaks the rule, and it left out whole runs. Inputs that differ only
in what the program does not read share a run, so one failing input dropped
the rest. ``stratum.detected`` now leaves out failing inputs one by one, and
labels judge the original on the same input as the mutant.

**Census.** Every A6 drift site and every CON site (A15) of every seed
program with a proven real defect (``benchmark.defective()``; CBACT04C is the
stratum's), sorted and labelled by the rulebook before detection, as A9 does
(``stratum.sort_sites``, ``stratum.label``). No sample and no seed.

**Arms**, the sweep alone in each:

- ``by input``: failing inputs left out one by one, with A15's bypass
  (gated);
- ``by run``: whole runs left out, as A10 and A15 did, with the bypass;
- ``no bypass``: by input, A4's containment.

The gates (``docs/tasks/A16.md``) were fixed before the census was sorted.

    python -m cobol_archaeologist.defective [sites|label|score]
"""

from __future__ import annotations

import json
import multiprocessing
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

from cobol_archaeologist import benchmark, detect, mutate, stratum
from cobol_archaeologist.bind import Binding
from cobol_archaeologist.stats import exact_binomial_interval

OUT = detect.ROOT / "data" / "defective"
WORKERS = 12
RECALL, LOWER = 0.80, 0.70  # A10's recall gate
# Apart: a CON edit is also a CR edit, so together dedupe would drop it.
OPERATOR_SETS: tuple[dict[str, mutate.Operator], ...] = (
    mutate.DRIFT,
    mutate.CONTRADICTION,
)
ARMS = {
    "by input": ("input", True),
    "by run": ("run", True),
    "no bypass": ("input", False),
}


def programs() -> list[str]:
    """Seed programs with a proven real defect."""
    return sorted(
        n
        for n in benchmark.defective()
        if Binding.load(detect.BINDINGS / f"{n}.json").corpus is None
    )


def _ops(row: dict[str, Any]) -> dict[str, mutate.Operator]:
    return mutate.CONTRADICTION if row["operator"] == "CON" else mutate.DRIFT


def _score(row: dict[str, Any]) -> dict[str, Any]:
    name = row["program"]
    m = {x.id: x for x in stratum.sites(name, _ops(row))}[row["id"]]
    _, program, _ = stratum._setup(name)
    out: dict[str, Any] = {}
    with tempfile.TemporaryDirectory(prefix="a16_") as tmp:
        path = stratum.variant(program, m, Path(tmp))
        for arm, (by, bypass) in ARMS.items():
            check = stratum.detected(name, path, bypass=bypass, by=by)
            out[arm] = any(f.proven for f in check.findings)
    return out


def score(rows: list[dict[str, Any]]) -> None:
    todo = [r for r in rows if r.get("label") in ("violating", "conformant change")]
    with multiprocessing.get_context("fork").Pool(WORKERS) as pool:
        for r, found in zip(todo, pool.imap(_score, todo), strict=True):
            r.update(found)
            print(
                f"{r['program']:9} {r['operator']:4} {r['line']:4} {r['label']:18} "
                + " ".join(f"{a}={found[a]:d}" for a in ARMS),
                flush=True,
            )


def gate(rows: list[dict[str, Any]], arm: str, operators: set[str]) -> dict[str, Any]:
    mine = [r for r in rows if r["operator"] in operators]
    violating = [r for r in mine if r.get("label") == "violating"]
    conformant = [r for r in mine if r.get("label") == "conformant change"]
    k, n = sum(bool(r.get(arm)) for r in violating), len(violating)
    return {
        "violating": n,
        "found": k,
        "recall": k / n if n else None,
        "interval": list(exact_binomial_interval(k, n)) if n else None,
        "conformant changes": len(conformant),
        "with findings": [
            f"{r['program']}:{r['operator']}:{r['line']}"
            for r in conformant
            if r.get(arm)
        ],
    }


def results(rows: list[dict[str, Any]]) -> dict[str, Any]:
    drift, con = set(mutate.DRIFT), {"CON"}
    g = gate(rows, "by input", drift)
    out: dict[str, Any] = {
        f"{name}, {arm}": gate(rows, arm, ops)
        for name, ops in (("A6 drift", drift), ("CON", con))
        for arm in ARMS
    }
    out["pass"] = {
        "recall": g["recall"] is not None
        and g["recall"] >= RECALL
        and g["interval"][0] >= LOWER,
        "no finding on a conformant change": not any(
            gate(rows, "by input", drift | con)["with findings"]
        ),
    }
    return out


def report(rows: list[dict[str, Any]]) -> str:
    r = results(rows)
    count = Counter(x["status"] for x in rows)
    labels = Counter(
        (x["operator"] == "CON", x.get("label"))
        for x in rows
        if x["status"] == "observable"
    )

    def line(name: str, g: dict[str, Any]) -> str:
        rec = "n/a" if g["recall"] is None else f"{g['recall']:.3f}"
        iv = g["interval"] and f"[{g['interval'][0]:.3f}, {g['interval'][1]:.3f}]"
        return (
            f"| {name} | {g['violating']} | {g['found']} | {rec} | {iv or 'n/a'} | "
            f"{g['conformant changes']} | {len(g['with findings'])} |"
        )

    out = [
        "# A16 planted drift in programs with a real defect",
        "",
        "Generated by `python -m cobol_archaeologist.defective`.",
        "",
        f"Sites: {len(rows)} in {len({x['program'] for x in rows})} programs. "
        + ", ".join(f"{k} {v}" for k, v in sorted(count.items()))
        + ".",
        "",
        "Observable sites by label: "
        + ", ".join(
            f"{'CON' if c else 'A6'} {k} {v}"
            for (c, k), v in sorted(labels.items(), key=str)
        )
        + ".",
        "",
        (
            "| Set | Violating | Found | Recall | 95% interval | Conformant changes "
            "| With findings |"
        ),
        "| --- | --- | --- | --- | --- | --- | --- |",
        *(line(k, v) for k, v in r.items() if k != "pass"),
        "",
        "Gates: "
        + ", ".join(f"{k}: {'pass' if v else 'FAIL'}" for k, v in r["pass"].items())
        + ".",
        "",
        "Violating sites missed by the gated arm:",
        "",
        *(
            f"- {x['program']} {x['operator']} line {x['line']}: "
            f"`{' '.join(x['after'].split())[:60]}` (by run: "
            f"{'found' if x.get('by run') else 'missed'})"
            for x in rows
            if x.get("label") == "violating" and not x.get("by input")
        ),
        "",
    ]
    return "\n".join(out)


def main(argv: list[str]) -> int:
    OUT.mkdir(exist_ok=True)
    path = OUT / "sites.json"
    step = argv[0] if argv else "all"
    if step in ("all", "sites"):
        rows = [
            r
            for name in programs()
            for ops in OPERATOR_SETS
            for r in stratum.sort_sites(name, ops)
        ]
        path.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    rows = json.loads(path.read_text(encoding="utf-8"))
    if step in ("all", "label"):
        for ops in OPERATOR_SETS:
            stratum.label([r for r in rows if r["operator"] in ops], ops)
        path.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    if step in ("all", "score"):
        score(rows)
        path.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    if any("by input" in r for r in rows):
        (OUT / "results.json").write_text(
            json.dumps(results(rows), indent=1) + "\n", encoding="utf-8"
        )
        (OUT / "results.md").write_text(report(rows), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
