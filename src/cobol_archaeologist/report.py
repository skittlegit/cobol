"""A12: the report, generated from the committed results only.

    python -m cobol_archaeologist.report      # writes docs/report.md

It runs nothing: every number comes from a results file another task wrote
(A7 detection, A8 Claude's inputs, A9 stratum, A10 benchmark, A11 patches)
or from the rulebook, the bindings, the regulation text and the chapter
triage in ``data/report/triage.json``. ``tests/test_report.py`` fails when
``docs/report.md`` is not what this module writes.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from cobol_archaeologist import rules

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUT = ROOT / "docs" / "report.md"
DOCS = {
    "rbi-commercial-banks-cc-dc-directions-2025": (
        "RBI Credit and Debit Card Directions 2025",
        "RBI-Commercial-Banks-CC-DC-Directions-2025",
    ),
    "rbi-kyc-directions-2025": ("RBI KYC Directions 2025", "RBI-KYC-Directions-2025"),
}
# Real defects proven after A7, with the class the evidence supports.
LATER = {
    "T6BO05": (
        "A8",
        "D1",
        (
            "Whole per cent with a 16-100 range: a share of 11-15% is not flagged. "
            "Found by Claude's inputs; the sweep's boundary values miss it."
        ),
    ),
    "CBTRN02C": (
        "A10",
        "none",
        (
            "The projected balance goes into a field one digit too small, with no size "
            "check, so a balance of 1,000,000,000.00 or more passes the credit-limit "
            "test. A field overflow, none of D1-D6. Found by a blind session's inputs."
        ),
    ),
}


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _name(program: str) -> str:
    return Path(program).stem


def _show(x: dict[str, Any]) -> str:
    return ", ".join(f"{k}={v}" for k, v in x.items())


def _cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def _plain(text: str) -> str:
    """Evidence strings carry Python reprs of decimals; show the number."""
    return re.sub(r"Decimal\('([^']*)'\)", r"\1", str(text))


def _depends(detection: dict[str, Any]) -> bool:
    """Some run of the program breaks one reading of its rule but not all."""
    return bool((detection.get("depends_on_reading") or {}).get("runs"))


# ------------------------------------------------------------------ inputs


def detections() -> dict[str, dict[str, Any]]:
    return {_name(r["program"]): r for r in _load(DATA / "detect" / "results.json")}


def bindings() -> dict[str, dict[str, Any]]:
    return {
        p.stem: _load(p)
        for p in sorted((DATA / "bindings").glob("*.json"))
        if p.stem.isupper()
    }


def programs() -> list[str]:
    folders = [DATA / "programs" / "seed", DATA / "programs" / "temporal"]
    return sorted({p.stem for f in folders for p in f.glob("*.cbl")})


def benchmark() -> dict[str, Any]:
    return _load(DATA / "benchmark" / "scores.json")


def patches() -> dict[str, dict[str, Any]]:
    gated = {r["program"]: r for r in _load(DATA / "fix" / "results.json")}
    out = {}
    for p in sorted((DATA / "fix").glob("*.json")):
        if p.stem.isupper():
            out[p.stem] = {**_load(p), "gate": gated.get(p.stem)}
    return out


# ----------------------------------------------------------------- content


def real_findings() -> list[dict[str, Any]]:
    """Every proven finding on unmodified code: A7's, then later ones."""
    out = []
    for name, r in sorted(detections().items()):
        for f in r["findings"]:
            if f["proven"]:
                out.append({**f, "program": name, "found": "A7"})
    scores = benchmark()["rows"]
    for name, (task, cls, why) in LATER.items():
        row = next(r for r in scores if r["kind"] == "base" and r["program"] == name)
        f = row["findings"][0]
        out.append(
            {
                "program": name,
                "found": task,
                "rule": bindings()[name]["rule"],
                "kind": f["kind"],
                "inputs": f["inputs"],
                "outputs": f["outputs"],
                "required": {},
                "class": cls,
                "evidence": why,
            }
        )
    return out


def coverage() -> list[dict[str, Any]]:
    """Paragraphs per chapter of the two documents in force, the encoded
    ones and the triage category."""
    triage = _load(DATA / "report" / "triage.json")
    encoded: dict[str, set[str]] = defaultdict(set)
    for record in _jsonl(DATA / "regulations" / "clauses.jsonl"):
        clause = record["clause"]
        encoded[clause["doc"]].add(clause["clause_id"])
    rows = []
    for stem, (title, doc) in DOCS.items():
        chunks = _jsonl(DATA / "regulations" / "text" / f"{stem}.jsonl")
        chapter_of: dict[str, str] = {}
        first: dict[str, str] = {}
        paragraphs: dict[str, set[str]] = defaultdict(set)
        for c in chunks:
            if not c["clause_id"] or not c["heading_path"]:
                continue
            chapter = re.match(r"Chapter [IVX]+", c["heading_path"][0])
            if chapter and c["clause_id"] not in first:
                # A paragraph split across a chapter break counts once, in
                # the chapter where it starts.
                first[c["clause_id"]] = chapter.group()
                paragraphs[chapter.group()].add(c["clause_id"])
                chapter_of.setdefault(c["clause_id"].split("(")[0], chapter.group())
        found: dict[str, int] = Counter()
        for clause_id in encoded[doc]:
            chapter = chapter_of.get(clause_id.split("(")[0])
            if chapter:
                found[chapter] += 1
        for chapter, ids in paragraphs.items():
            t = triage[stem][chapter]
            rows.append(
                {
                    "document": title,
                    "chapter": chapter,
                    "paragraphs": len(ids),
                    "encoded": found[chapter],
                    "category": t["category"],
                    "why": t["why"],
                }
            )
    return rows


# ------------------------------------------------------------------ render


def _summary(
    real: list[dict[str, Any]], scores: dict[str, Any], fixes: dict[str, Any]
) -> list[str]:
    detected = detections()
    bound = bindings()
    unbound = _load(DATA / "bindings" / "unbound.json")
    g = scores["gates"]
    passed = sum(1 for k, v in g.items() if k != "all pass" and v["pass"])
    gated = sum(1 for k in g if k != "all pass")
    patched = sum(1 for p in fixes.values() if p["gate"] and p["gate"]["pass"])
    defective = sorted({f["program"] for f in real})
    return [
        "## Summary",
        "",
        (
            f"- **Programs:** {len(programs())} COBOL programs (the seed and temporal sets, which include CardDemo's CBACT04C and CBTRN02C): "
            f"{len(bound)} bound to a rule, {len(unbound)} with a recorded reason they are not."
        ),
        (
            f"- **Rulebook:** {len(rules.VERSIONS)} rules in "
            f"{sum(len(v) for v in rules.VERSIONS.values())} versions, from "
            f"{len(_jsonl(DATA / 'regulations' / 'clauses.jsonl'))} clause records."
        ),
        (
            f"- **Real defects:** {len(real)} proven findings on {len(defective)} unmodified "
            f"programs ({sum(1 for f in real if f['found'] == 'A7')} from the A7 sweep, "
            f"the rest from Claude's inputs in A8 and A10). Each is a GnuCOBOL run that breaks "
            "every reading of its rule."
        ),
        f"- **Detection runs (A7):** {sum(r['runs'] for r in detected.values())}.",
        (
            f"- **Blind benchmark (A10):** {passed} of {gated} gates pass on the test seed. "
            "Details below."
        ),
        (
            f"- **Patches (A11):** {patched} of {len(defective)} defective programs patched and "
            "through the patch gate."
        ),
        *_recheck_line(),
        *_contradiction_line(),
        *_defective_line(),
        *_growth_line(),
        *_accounts_line(),
        "",
    ]


def recheck() -> dict[str, Any] | None:
    path = DATA / "recheck" / "scores.json"
    return _load(path) if path.exists() else None


def contradiction() -> dict[str, Any] | None:
    path = DATA / "contradiction" / "results.json"
    return _load(path) if path.exists() else None


def _recall(g: dict[str, Any]) -> str:
    lo, hi = g["interval"]
    return f"{g['found']} of {g['violating']} (95% interval {lo:.2f}–{hi:.2f})"


def defective() -> dict[str, Any] | None:
    path = DATA / "defective" / "results.json"
    return _load(path) if path.exists() else None


def _defective_line() -> list[str]:
    r = defective()
    if r is None:
        return []
    g = r["A6 drift, by input"]
    passed = sum(r["pass"].values())
    return [
        (
            f"- **Drift in programs with a defect (A16):** {_recall(g)} found; "
            f"{passed} of {len(r['pass'])} gates pass "
            f"({len(g['with findings'])} conformant changes with findings)."
        )
    ]


def _defective() -> list[str]:
    r = defective()
    if r is None:
        return []
    g, old, con = r["A6 drift, by input"], r["A6 drift, by run"], r["CON, by input"]
    return [
        "## Drift in programs with a defect (A16)",
        "",
        (
            "A census of every A6 and CON site in the 33 seed programs with a real "
            "defect, sorted and labelled before detection; the original's failing "
            "inputs are left out one by one, where A10 and A15 left out whole runs "
            "([A16](tasks/A16.md))."
        ),
        "",
        (
            f"- **Recall (gated, at least 0.80, lower bound 0.70):** {_recall(g)}; "
            f"leaving out whole runs found {old['found']}. CON: {_recall(con)}."
        ),
        (
            f"- **Conformant changes with findings (gated, none):** "
            f"{len(g['with findings'])} of {g['conformant changes']}: "
            f"{', '.join(g['with findings'])}. **Fails.** These are LATEFEE1's own "
            "invariance defect carried into its variants. Fixed after the run (post "
            "hoc): a variant's invariance findings no longer count when the original "
            "already breaks that invariance."
        ),
        "",
    ]


def growth(folder: str = "growth") -> dict[str, Any] | None:
    path = DATA / folder / "results.json"
    return _load(path)["score"] if path.exists() else None


def _growth_line() -> list[str]:
    s = growth()
    if s is None:
        return []
    return [
        (
            f"- **New rules on new programs (A17):** {s['found']} of {s['defective']} "
            f"programs with a defect found, {s['false_alarms']} of {s['conformant']} "
            "without one with a finding."
        )
    ]


def _accounts_line() -> list[str]:
    s = growth("accounts")
    if s is None:
        return []
    return [
        (
            f"- **KYC account rules and date classes (A19):** {s['found']} of "
            f"{s['defective']} programs with a defect found, {s['class_right']} with the "
            f"intended class; {s['false_alarms']} of {s['conformant']} without one with "
            "a finding."
        )
    ]


def _accounts() -> list[str]:
    s = growth("accounts")
    if s is None:
        return []
    rows = [
        f"| {r['program']} | {r['rule']} | {r['intended'] or 'none'} | "
        f"{r['findings']} | {', '.join(r['classes']) or '-'} |"
        for r in s["rows"]
    ]
    return [
        "## KYC account rules and drift classes for dates (A19)",
        "",
        (
            "Six rules from the KYC accounts paragraphs (25(3), 25(4), 25(6), 28(1), "
            "28(4)(v), 42(2)), each encoded twice, the second time blind, with a "
            "classifier that reads D1 and D5 from where a date period's edge falls. "
            "The classifier, the rules, nineteen programs and the key were committed "
            "before detection ran ([A19](tasks/A19.md))."
        ),
        "",
        (
            f"- **Found:** {s['found']} of {s['defective']} programs with a defect; "
            f"{s['false_alarms']} of {s['conformant']} without one have a finding."
        ),
        (
            f"- **Class:** {s['class_right']} of {s['defective']} as intended, on the "
            "frozen run. Claude wrote the programs, the key and the classifier."
        ),
        "",
        "| Program | Rule | Written with | Findings | Class |",
        "| --- | --- | --- | --- | --- |",
        *rows,
        "",
    ]


def _growth() -> list[str]:
    s = growth()
    if s is None:
        return []
    rows = [
        f"| {r['program']} | {r['rule']} | {r['intended'] or 'none'} | "
        f"{r['findings']} | {', '.join(r['classes']) or '-'} |"
        for r in s["rows"]
    ]
    return [
        "## New rules on new programs (A17)",
        "",
        (
            "Three rules past the first 21 paragraphs (KYC 65(2) CKYCR upload, KYC 67 "
            "stale instruments, card 79 notice of changed terms), each encoded twice, "
            "the second time blind. Nine programs written for them, three per rule, "
            "with the intended defects committed before detection "
            "([A17](tasks/A17.md))."
        ),
        "",
        (
            f"- **Found:** {s['found']} of {s['defective']} programs with a defect; "
            f"{s['false_alarms']} of {s['conformant']} without one have a finding."
        ),
        (
            f"- **Class:** {s['class_right']} of {s['defective']} as intended. The "
            "classifier's D1 and D5 evidence uses thresholds on numeric inputs; these "
            "rules take dates, so it has none to use. Claude wrote both the programs "
            "and the rules."
        ),
        "",
        "| Program | Rule | Written with | Findings | Class |",
        "| --- | --- | --- | --- | --- |",
        *rows,
        "",
    ]


def _contradiction_line() -> list[str]:
    r = contradiction()
    if r is None:
        return []
    ok = all(r["pass"].values())
    return [
        (
            f"- **Contradiction drift and the bypass (A15):** D3 recall "
            f"{_recall(r['census'])}; stratum recall with the bypass "
            f"{r['stratum (reported, seen in A10)']['found']} of 18, post hoc; "
            f"{'all three gates pass' if ok else '**a gate fails**'}."
        )
    ]


def _contradiction() -> list[str]:
    r = contradiction()
    if r is None:
        return []
    c, s, s4 = (
        r["census"],
        r["stratum (reported, seen in A10)"],
        r["stratum without bypass"],
    )
    return [
        "## Contradiction drift and the bypass proof (A15)",
        "",
        (
            "A6 had no operator for D3. CON moves one place of a value the program "
            "uses on several lines. Every CON site of every bound program was sorted "
            "and labelled by the rulebook before detection, as A9 does. Detection is "
            "the sweep alone ([A15](tasks/A15.md))."
        ),
        "",
        (
            f"- **D3 recall (gated, at least 0.60):** {_recall(c)}. "
            f"Conformant changes with findings: {len(c['with findings'])} of "
            f"{c['conformant changes']}."
        ),
        (
            "- **The bypass:** a run that skips the governing paragraph proves a "
            "finding when the previous version runs that paragraph on the same input "
            f"and holds. On A9's stratum it finds {s['found']} of {s['violating']} "
            f"violating sites against {s4['found']} without it, with "
            f"{len(s['with findings'])} findings on {s['conformant changes']} "
            "conformant changes. This is post hoc: the bypass was designed after "
            "A10's five misses."
        ),
        (
            "- **Misses:** all three missed D3 sites are in closure programs with a "
            "real defect that do not read every day count the rule uses. Detection "
            "drops the original's failing runs, and many inputs that differ only in "
            "an unread count share a run, so the inputs that showed the new defect "
            "were dropped with them."
        ),
        "",
    ]


def _recheck_line() -> list[str]:
    r = recheck()
    if r is None:
        return []
    g = r["gate"]
    return [
        (
            f"- **Conformant programs, again (A13):** {len(g['with proven findings'])} proven "
            f"findings on {g['cases']} programs with no known defect ({g['patched']} of them "
            f"A11 patches); the gate {'passes' if g['pass'] else '**fails**'}."
        )
    ]


def _recheck() -> list[str]:
    r = recheck()
    if r is None:
        return []
    g, rep = r["gate"], r["reported"]
    breaks = [
        row
        for row in r["rows"]
        if (row["session"]["claim"] or {}).get("claim") == "breaks"
    ]
    sessions = len({row["session name"] for row in r["rows"]})
    out = [
        "## Conformant programs, again (A13)",
        "",
        (
            "A10's conformant-programs gate, run once more on a new seed: every bound "
            f"program with no defect known at the freeze ({g['originals']}) and every A11 "
            f"patch ({g['patched']}), in {sessions} "
            "blind sessions run as in A10. "
            f"Proven findings: {len(g['with proven findings'])}. "
            f"**Pass:** {'yes' if g['pass'] else 'no'}. The other A10 gates keep their "
            "A10 result; McNemar is not rerun, as a power test showed it cannot reach "
            "p < 0.05 on these programs ([A13](tasks/A13.md))."
        ),
        "",
        f"- **Claims:** {', '.join(f'{k} {v}' for k, v in rep['claims'].items())}.",
        f"- **Cost:** ${rep['cost (USD)']:.2f}.",
    ]
    for row in breaks:
        claim = row["session"]["claim"]
        out.append(
            f"- **{row['id']}**, claimed to break, not proven: {_cell(claim.get('why', ''))}"
        )
    out.append("")
    return out


def _gates(scores: dict[str, Any]) -> list[str]:
    g = scores["gates"]
    names = {
        "reproduce": "Findings reproduce three times in a fresh directory",
        "benign": "No findings on benign edits",
        "conformant programs": "No findings on programs without a known defect",
        "non-violating mutants": "No proven findings on mutants that break no reading",
        "recall": "Recall on violating mutants >= 0.80, lower bound >= 0.70",
        "per class": "Recall >= 0.70 per class with 30 or more violating",
        "mcnemar": "Sweep + Claude beats sweep + random, McNemar p < 0.05",
        "stratum": "Third-party stratum recall >= 0.60, no unexplained findings",
        "secondary or disputed rules": "No proven findings from secondary or disputed rules",
    }
    out = [
        "## Blind benchmark (A10)",
        "",
        "| Gate | Result | Pass |",
        "| --- | --- | --- |",
    ]
    for key, label in names.items():
        gate = g[key]
        shown = {k: v for k, v in gate.items() if k not in ("pass", "classes")}
        if key == "per class":
            shown = {
                c: f"{v['found']}/{v['violating']}"
                for c, v in gate["classes"].items()
                if v["violating"]
            }
        text = ", ".join(
            f"{k} {round(v, 3) if isinstance(v, float) else v}"
            for k, v in shown.items()
        )
        out.append(
            f"| {label} | {_cell(text)} | {'yes' if gate['pass'] else '**no**'} |"
        )
    out += [
        "",
        (
            "- **No findings on programs without a known defect:** fails on CardDemo "
            "CBTRN02C. The blind session found a real defect there that no earlier task had "
            "proven. The frozen gate counts only defects known before A10."
        ),
        (
            "- **McNemar:** the sweep alone finds every violating mutant, so Claude's inputs "
            "and random inputs tie. Claude's inputs mattered only on real code: T6BO05 and "
            "CBTRN02C are found with them and missed without."
        ),
        "",
    ]
    return out


def _real(real: list[dict[str, Any]], fixes: dict[str, Any]) -> list[str]:
    bound = bindings()
    out = [
        "## Real-code findings",
        "",
        (
            "Each row is a GnuCOBOL run of the unmodified program whose outputs break every "
            "reading of the rule. The binding says how rule inputs reach the program; its "
            "notes are quoted."
        ),
        "",
        "| Program | Found | Rule | Class | Input | Output | Binding notes | Patch |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for f in real:
        p = fixes.get(f["program"])
        status = (
            "none"
            if p is None
            else ("passes" if p["gate"] and p["gate"]["pass"] else "fails")
        )
        out.append(
            f"| {f['program']} | {f['found']} | {f['rule']} | {f['class']} "
            f"| {_cell(_show(f['inputs']))} | {_cell(_show(f['outputs']))} "
            f"| {_cell(bound[f['program']].get('notes', ''))} | {status} |"
        )
    out += ["", "**Evidence for each class:**", ""]
    out += [f"- {f['program']} ({f['class']}): {_plain(f['evidence'])}" for f in real]
    out.append("")
    return out


def _rules(real: list[dict[str, Any]]) -> list[str]:
    detected = detections()
    by_rule: dict[str, list[str]] = defaultdict(list)
    for name, b in bindings().items():
        by_rule[b["rule"]].append(name)
    failing = defaultdict(set)
    for f in real:
        failing[f["rule"]].add(f["program"])
    out = [
        "## Per rule",
        "",
        (
            "| Rule | Citation (in force) | Versions | Source | Bound programs | Proven defects "
            "| Depends on reading, no proven defect |"
        ),
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for rule_id, versions in sorted(rules.VERSIONS.items()):
        current = rules.RULES[rule_id]
        reading = sorted(
            n
            for n in by_rule[rule_id]
            if n not in failing[rule_id] and _depends(detected.get(n, {}))
        )
        out.append(
            f"| {rule_id} | {_cell(current.cite)} | {len(versions)} | {current.source} "
            f"| {len(by_rule[rule_id])} | {len(failing[rule_id])} | {', '.join(reading) or '-'} |"
        )
    out.append("")
    return out


def _programs(real: list[dict[str, Any]], fixes: dict[str, Any]) -> list[str]:
    detected = detections()
    bound = bindings()
    unbound = _load(DATA / "bindings" / "unbound.json")
    defects = {f["program"] for f in real}
    out = [
        "## Per program",
        "",
        "| Program | Rule | Runs (A7) | Result | Patch |",
        "| --- | --- | --- | --- | --- |",
    ]
    for name in programs():
        if name not in bound:
            out.append(
                f"| {name} | - | - | not bound: {_cell(unbound.get(name, '?'))} | - |"
            )
            continue
        r = detected.get(name, {})
        if name in defects:
            result = "proven defect"
        elif _depends(r):
            result = "depends on reading"
        else:
            result = "no finding"
        p = fixes.get(name)
        patch = (
            "-"
            if p is None
            else ("passes" if p["gate"] and p["gate"]["pass"] else "fails")
        )
        if name in defects and p is None:
            patch = "not patched"
        out.append(
            f"| {name} | {bound[name]['rule']} | {r.get('runs', '-')} | {result} | {patch} |"
        )
    out.append("")
    return out


def _coverage() -> list[str]:
    rows = coverage()
    out = [
        "## Regulation coverage",
        "",
        (
            "Numbered paragraphs of the two documents in force, by chapter. The category is "
            "a chapter-level triage (`data/report/triage.json`); encoded paragraphs are the "
            "clause records the rulebook implements."
        ),
        "",
        "| Document | Chapter | Paragraphs | Encoded | Category | Why |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        out.append(
            f"| {r['document']} | {r['chapter']} | {r['paragraphs']} | {r['encoded']} "
            f"| {r['category']} | {_cell(r['why'])} |"
        )
    total = sum(r["paragraphs"] for r in rows)
    encoded = sum(r["encoded"] for r in rows)
    by_cat = Counter()
    for r in rows:
        by_cat[r["category"]] += r["paragraphs"]
    out += [
        "",
        f"**{encoded} of {total} paragraphs are encoded.** Paragraphs by category: "
        + ", ".join(f"{k} {v}" for k, v in sorted(by_cat.items()))
        + ". Running code can check only the decisions; policy, governance and "
        "disclosure need other evidence.",
        "",
    ]
    return out


LIMITS = [
    "## Limitations",
    "",
    (
        "- **Claude wrote both the mutation operators and the detection.** In A10 Claude "
        "named a planted mutant's line from the source alone in 138 of 145 cases. Planted "
        "recall says the oracle works; it says little about finding drift Claude did not "
        "plant. The third-party stratum (18 sites) and real RBI change events (3 instances) "
        "are the only independent checks."
    ),
    (
        "- **Small programs.** The seed programs are short; the sweep already covers "
        "almost every statement, so Claude's inputs could not beat random inputs on "
        "planted drift."
    ),
    "- **D3 (contradiction)** has no mutation operator and no test case.",
    (
        "- **GnuCOBOL is not IBM Enterprise COBOL.** Every finding is rerun under "
        "TRUNC(BIN) and with full-precision intermediates; behaviour only a mainframe "
        "shows is not modelled."
    ),
    (
        "- **Para 23(5) as amended in 2026** is read only from secondary copies, so it "
        "produces no proven findings until the RBI PDF is pinned."
    ),
    (
        "- **Fields without decimals.** An input that does not fit the field it is read "
        "into is refused, never run. So a share of 10.50% read into a whole-per-cent field "
        "(T6BO05) or a balance with paise read into a whole-rupee one (OVRLIM1) cannot be "
        "proven wrong, though A13's sessions claimed both. Whether the upstream data can "
        "carry those values is outside the programs."
    ),
    (
        "- **An abended run is never judged.** A program that hangs or abends where the "
        "rule requires an outcome is not a finding. T6CL02 and T6CL05 hung at 99 elapsed "
        "days (a two-digit loop index), found only by a blind session's claim in A14; "
        "their patches now widen the index, the originals still hang."
    ),
    (
        "- **CBACT04C's patch is a cap, not a redesign.** The shipped rate table still "
        "gives payments 0%, and interest is still charged per category; the patch caps "
        "each account's interest at what the rule allows on its net balance."
    ),
    "",
]


def render() -> str:
    real = real_findings()
    scores = benchmark()
    fixes = patches()
    out = [
        "# COBOL Archaeologist: report",
        "",
        (
            "Generated by `python -m cobol_archaeologist.report` from the committed results; "
            "do not edit by hand. Method, gates and every task: [plan](plan.md), "
            "[status](../STATUS.md)."
        ),
        "",
        *_summary(real, scores, fixes),
        *_gates(scores),
        *_recheck(),
        *_contradiction(),
        *_defective(),
        *_growth(),
        *_accounts(),
        *_real(real, fixes),
        *_rules(real),
        *_coverage(),
        *_programs(real, fixes),
        *LIMITS,
    ]
    return "\n".join(out)


def main(argv: list[str]) -> int:
    OUT.write_text(render(), encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
