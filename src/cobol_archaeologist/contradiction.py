"""A15: contradiction drift (D3) and the bypass proof.

**Contradiction census.** The CON operator (:data:`mutate.CONTRADICTION`)
moves one place of a value the program uses on several lines, so two parts
of the program hold different versions of it. Every CON site of every bound
program is a case: a census, so no sample and no seed. Each site is sorted
as A9 sorts the stratum (:func:`stratum.sort_sites`) and each observable one
labelled by the rulebook alone (:func:`stratum.label`), before detection
runs.

**Bypass.** A run that breaks every reading without reaching the binding's
governing paragraph is proven when the previous version, here the base
program, reaches that paragraph on the same input and does not break the
rule there (``prove.judge(previous=...)``). A program with no previous
version keeps A4's rule.

**Scoring.** Detection is the sweep alone, on the variant's own sweep inputs,
with the base's failing inputs left out (:func:`stratum.detected`), once with
the bypass and once without. Claude's inputs are not used: in A10 they tied
random inputs on planted drift. The A9 stratum, all 42 observable sites, is
scored the same way; its 18 violating sites were seen in A10, so its number
is reported, not gated.

The gates (``docs/tasks/A15.md``) were fixed before the census was sorted.

    python -m cobol_archaeologist.contradiction [sites|label|score]
"""

from __future__ import annotations

import json
import multiprocessing
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

from cobol_archaeologist import detect, mutate, stats, stratum

OUT = detect.ROOT / "data" / "contradiction"
WORKERS = 12
RECALL = 0.60  # the A10 stratum gate's level: most sites are CardDemo's


def programs() -> list[str]:
    """Bound programs with at least one CON site."""
    return [
        p.stem for p in detect.bindings() if stratum.sites(p.stem, mutate.CONTRADICTION)
    ]


def _score(row: dict[str, Any]) -> dict[str, Any]:
    """Detection on one labelled site, with and without the bypass."""
    name = row["program"]
    m = {x.id: x for x in stratum.sites(name, _ops(row))}[row["id"]]
    _, program, _ = stratum._setup(name)
    out: dict[str, Any] = {}
    with tempfile.TemporaryDirectory(prefix="a15_") as tmp:
        path = stratum.variant(program, m, Path(tmp))
        for arm, bypass in (("strict", False), ("bypass", True)):
            check = stratum.detected(name, path, bypass=bypass)
            proven = [f for f in check.findings if f.proven]
            out[arm] = bool(proven)
            if bypass:
                out["findings"] = [
                    {
                        "kind": f.kind,
                        "inputs": {k: str(v) for k, v in f.inputs.items()},
                        "outputs": {k: str(v) for k, v in f.outputs.items()},
                        "reached": f.reached,
                        "bypass": f.bypass,
                        "proven": f.proven,
                    }
                    for f in check.findings
                ]
    return out


def _ops(row: dict[str, Any]) -> dict[str, mutate.Operator]:
    return mutate.CONTRADICTION if row["operator"] == "CON" else mutate.DRIFT


def score(rows: list[dict[str, Any]]) -> None:
    todo = [r for r in rows if r.get("label") in ("violating", "conformant change")]
    with multiprocessing.get_context("fork").Pool(WORKERS) as pool:
        for r, found in zip(todo, pool.imap(_score, todo), strict=True):
            r.update(found)
            print(
                f"{r['program']:9} {r['operator']:4} {r['line']:4} {r['label']:18} "
                f"strict={found['strict']} bypass={found['bypass']}",
                flush=True,
            )


def gate(rows: list[dict[str, Any]], arm: str = "bypass") -> dict[str, Any]:
    """Recall on violating sites and findings on conformant changes."""
    violating = [r for r in rows if r.get("label") == "violating"]
    conformant = [r for r in rows if r.get("label") == "conformant change"]
    found = sum(bool(r.get(arm)) for r in violating)
    n = len(violating)
    flagged = [f"{r['program']}:{r['line']}" for r in conformant if r.get(arm)]
    return {
        "violating": n,
        "found": found,
        "recall": found / n if n else None,
        "interval": list(stats.exact_binomial_interval(found, n)) if n else None,
        "conformant changes": len(conformant),
        "with findings": flagged,
    }


def stratum_rows() -> list[dict[str, Any]]:
    rows = json.loads((stratum.OUT / "sites.json").read_text(encoding="utf-8"))
    return [r for r in rows if r.get("label") in ("violating", "conformant change")]


def results(census: list[dict[str, Any]], strat: list[dict[str, Any]]) -> dict:
    g = gate(census)
    return {
        "census": g,
        "census without bypass": gate(census, "strict"),
        "stratum (reported, seen in A10)": gate(strat),
        "stratum without bypass": gate(strat, "strict"),
        "pass": {
            "recall": g["recall"] is not None and g["recall"] >= RECALL,
            "no finding on a conformant change": not g["with findings"],
            "no finding on a stratum conformant change": not gate(strat)[
                "with findings"
            ],
        },
    }


def report(census: list[dict[str, Any]], strat: list[dict[str, Any]]) -> str:
    r = results(census, strat)
    count = Counter(x["status"] for x in census)
    labels = Counter(x.get("label") for x in census if x["status"] == "observable")

    def line(name: str, g: dict[str, Any]) -> str:
        rec = "n/a" if g["recall"] is None else f"{g['recall']:.3f}"
        iv = g["interval"] and f"[{g['interval'][0]:.3f}, {g['interval'][1]:.3f}]"
        return (
            f"| {name} | {g['violating']} | {g['found']} | {rec} | {iv or 'n/a'} | "
            f"{g['conformant changes']} | {len(g['with findings'])} |"
        )

    out = [
        "# A15 contradiction census and bypass",
        "",
        "Generated by `python -m cobol_archaeologist.contradiction`.",
        "",
        f"CON sites: {len(census)} in {len({x['program'] for x in census})} programs. "
        + ", ".join(f"{k} {v}" for k, v in sorted(count.items()))
        + ".",
        "",
        "Observable sites by label: "
        + ", ".join(f"{k} {v}" for k, v in sorted(labels.items()))
        + ".",
        "",
        (
            "| Set | Violating | Found | Recall | 95% interval | Conformant changes "
            "| With findings |"
        ),
        "| --- | --- | --- | --- | --- | --- | --- |",
        line("Census, sweep with bypass (gated)", r["census"]),
        line("Census, sweep, A4 rule", r["census without bypass"]),
        line(
            "A9 stratum, sweep with bypass (reported)",
            r["stratum (reported, seen in A10)"],
        ),
        line("A9 stratum, sweep, A4 rule", r["stratum without bypass"]),
        "",
        "Gates: "
        + ", ".join(f"{k}: {'pass' if v else 'FAIL'}" for k, v in r["pass"].items())
        + ".",
        "",
        "| Program | Line | Edit | Label | A4 rule | Bypass |",
        "| --- | --- | --- | --- | --- | --- |",
        *(
            f"| {x['program']} | {x['line']} | `{' '.join(x['after'].split())[:50]}` | "
            f"{x['label']} | {'found' if x.get('strict') else '-'} | "
            f"{'found' if x.get('bypass') else '-'} |"
            for x in census
            if x.get("label") in ("violating", "conformant change")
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
            for r in stratum.sort_sites(name, mutate.CONTRADICTION)
        ]
        path.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    rows = json.loads(path.read_text(encoding="utf-8"))
    if step in ("all", "label"):
        stratum.label(rows, mutate.CONTRADICTION)
        path.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    strat_path = OUT / "stratum.json"
    if step in ("all", "score"):
        score(rows)
        path.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
        strat = stratum_rows()
        score(strat)
        strat_path.write_text(json.dumps(strat, indent=1) + "\n", encoding="utf-8")
    if strat_path.exists():
        strat = json.loads(strat_path.read_text(encoding="utf-8"))
        (OUT / "results.json").write_text(
            json.dumps(results(rows, strat), indent=1) + "\n", encoding="utf-8"
        )
        (OUT / "results.md").write_text(report(rows, strat), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
