"""A14: drift planted by a person, found blind.

Every planted defect so far was written by Claude, which also wrote the
detection. Here the user plants them. :func:`kit` exports every program with
no known defect (A13's 68 cases: 34 unmodified, 34 A11 patches) into a
folder outside the repository, each with its binding and its rule in plain
words. The user edits some copies and leaves the rest, without saying which.

Detection runs on every copy before anyone looks at what changed, so the
detector, its method and its sessions cannot be shaped by the answers:

1. ``kit``: the folder the user edits.
2. ``draw <freeze commit>``: A13's sessions (four of 17, dealt by the seed
   the commit gives) on the user's copies, built over each original's
   binding, so an edited ``binding.json`` changes nothing.
3. ``score``: proven findings per copy, with the sweep alone and with the
   session's inputs (the gated arm, A4's containment); the bypass of A15,
   with the original as the previous version, is reported. Then, and only
   then, each copy is compared with its original and labelled by the
   rulebook as A10 labels: **violating** if some input breaks every
   reading on the copy and not on the original, **depends on reading** if
   only some, else a **conformant change**; or **unchanged**. The label set
   is both sweeps, the session's inputs and :data:`LABEL_RANDOM` random
   ones seeded by the program's name.
4. ``archive``: the sessions and every changed copy into ``data/planted``.

    python -m cobol_archaeologist.planted kit|draw <commit>|score|archive
"""

from __future__ import annotations

import difflib
import json
import shutil
import sys
import tempfile
import zlib
from collections import Counter
from pathlib import Path
from typing import Any

from cobol_archaeologist import benchmark, cobc, detect, directed, fix, prove, recheck
from cobol_archaeologist.feasibility import random_inputs
from cobol_archaeologist.stats import exact_binomial_interval

OUT = detect.ROOT / "data" / "planted"
KIT = detect.ROOT.parents[1] / "cobol-planted"  # outside the repository
SESSIONS = detect.ROOT.parents[1] / "cobol-A14"  # outside the repository
LABEL_RANDOM = 2000
RECALL = 0.60  # A10's stratum level: defects Claude did not write

PLAIN = {
    "bo-partnership": (
        "KYC: a partner who owns or is entitled to MORE THAN 10% of a "
        "partnership's capital OR of its profits is a beneficial owner (it was "
        "15% before 17 October 2023)."
    ),
    "card-activation": (
        "Cards: a card not activated for MORE THAN 30 days from issue needs the "
        "holder's OTP consent to activate; if none comes within 7 working days of "
        "seeking it, the card is closed at no cost (a renewed or replaced card "
        "only once its dues are cleared)."
    ),
    "cic-update": (
        "Cards: after a settlement, update the credit bureau (CIC) within 30 days; "
        "while a dispute is open, hold back any default report."
    ),
    "ckycr-update": (
        "KYC: upload updated KYC information to the central registry (CKYCR) "
        "within 7 days of receiving it; later than that it is overdue."
    ),
    "closure-penalty": (
        "Cards: close a card within 7 working days of the request, when nothing "
        "is outstanding; after that pay the holder Rs 500 per calendar day of "
        "delay."
    ),
    "grievance-ombudsman": (
        "Cards: with no satisfactory reply 30 days after a complaint is lodged, "
        "the holder may go to the RBI Ombudsman (the program flags the complaint "
        "as eligible)."
    ),
    "kyc-periodic-updation": (
        "KYC: periodic updation is due at least every 2 years for high-risk "
        "customers, 8 years for medium and 10 years for low risk."
    ),
    "late-charge": (
        "Cards: a late charge only when MORE THAN 3 days past the due date, and "
        "only on the amount still outstanding after the due date, never on the "
        "total amount due."
    ),
    "charge-change-notice": (
        "Cards: a new, higher charge applies only to transactions on or after one "
        "month's notice; never to earlier ones."
    ),
    "no-capitalisation": (
        "Cards: no interest on unpaid taxes, levies and charges; interest only on "
        "the balance itself."
    ),
    "ovd-list": (
        "KYC: the officially valid documents (passport, driving licence, Aadhaar "
        "proof of possession, voter ID, NREGA job card, NPR letter) must be "
        "accepted."
    ),
    "over-limit-consent": (
        "Cards: a transaction that takes the balance above the credit limit is "
        "posted only with the holder's explicit consent."
    ),
    "refund-cutoff": (
        "Cards: crediting a refund or reversal above the LOWER of 1% of the credit "
        "limit and Rs 5,000 needs the holder's explicit consent."
    ),
    "sanctions-screening": (
        "KYC: no account for anyone on the two UN Security Council lists (other "
        "lists are the bank's own choice)."
    ),
    "unsolicited-penalty": (
        "Cards: charges on a card issued without being asked for are reversed, "
        "and the bank pays a penalty of twice those charges."
    ),
}

GUIDE = """# Plant defects for COBOL Archaeologist

Thanks for doing this. Claude wrote both the system and every defect it has
been tested on, so it may only be good at finding its own kind of mistakes.
Defects you write are the real test.

## What is here

`programs/` holds {n} small COBOL programs from an Indian bank's batch suite.
Each folder has:

- the program (`.cbl`) and any copybooks (`.cpy`) it uses;
- `binding.json`: which fields the program reads (`accept`) and prints
  (`display`);
- `RULE.md`: the RBI rule the program must follow, in plain words.

As far as anyone knows, every program here follows its rule today.

## What to do

1. **Pick about 20 programs** and in each, plant **one** defect: a change
   that makes the program break its rule for some input. Leave the other
   programs untouched.
2. Optionally, in 5 or so other programs, make a **harmless** change: a
   comment, spacing, renaming nothing the program uses. These test false
   alarms.
3. **Write your answer key outside this folder**, for example in
   `C:\\Users\\deepa\\cobol-planted-key.md`: for each program you changed,
   what you changed and why it breaks (or doesn't break) the rule. Claude
   will not open the key, or look at what changed, until detection has run.
4. Tell Claude "planted, done".

## Kinds of defect (any mix is fine)

| Kind | Example |
| --- | --- |
| Stale threshold | `IF WS-PCT > 10` becomes `IF WS-PCT > 15` (an old value) |
| Missing check | delete or bypass the test for consent, outstanding dues, an open dispute |
| Contradiction | two places that should agree use different limits (e.g. 30 days in one paragraph, 45 in another) |
| Stale list | drop a document type or a sanctions list from an accepted/blocked list |
| Boundary error | `>` becomes `>=`, or `<` becomes `<=`, at the rule's edge |
| Dead check | the check stays in the code but a flag or condition means it can never run |
| Your own idea | anything a tired programmer or an outdated spec could produce |

Subtle is good: the point is to find what a careful reviewer might miss.

## Ground rules

- Keep every field named in `binding.json` (the program must still read and
  print the same fields), and keep the `PROGRAM-ID`.
- The program should still compile; a defect is wrong behaviour, not broken
  syntax.
- One planted defect per program.
- Change only files inside `programs/`.
- If you want to undo a change, the originals are in the repository; ask
  Claude for a fresh copy of a folder.
"""


def kit(root: Path = KIT) -> list[str]:
    """Write the folder the user edits; returns the programs in it."""
    if root.exists() and any(root.iterdir()):
        raise SystemExit(f"{root} exists and is not empty: not overwritten")
    cases = recheck.cases()
    with tempfile.TemporaryDirectory(prefix="a14k_") as tmp:
        benchmark.write_session("kit", cases, Path(tmp), recheck.notes())
        source = Path(tmp) / "kit" / "programs"
        for folder in sorted(source.iterdir()):
            dest = root / "programs" / folder.name
            dest.mkdir(parents=True)
            for f in folder.iterdir():
                if f.name != "sweep.json":  # how detection works stays out
                    shutil.copy(f, dest / f.name)
            rule = json.loads((folder / "binding.json").read_text())["rule"]
            (dest / "RULE.md").write_text(
                f"# {folder.name}\n\n**Rule:** {PLAIN[rule]}\n", encoding="utf-8"
            )
    (root / "GUIDE.md").write_text(GUIDE.format(n=len(cases)), encoding="utf-8")
    return [c.program for c in cases]


# ------------------------------------------------------------------ cases


def original_case(name: str) -> benchmark.Case:
    """The kit program's original: an A11 patch or an unmodified program."""
    patched = {p.stem for p in fix.patches()} - recheck.AFTER_FREEZE
    return benchmark.Case("patched" if name in patched else "base", name)


def _sources(t: prove.Target) -> list[Path]:
    text = t.program.read_text(errors="replace")
    return [t.program, *cobc._copybooks(text, t.include), *t.modules]


def target(name: str, work: Path, root: Path = KIT) -> prove.Target:
    """The user's copy of ``name`` compiled in ``work``, with its original's
    binding (written to ``work/binding.json`` with the kit's notes)."""
    orig = benchmark.target(original_case(name), work / "original")
    data = json.loads(
        (root / "programs" / name / "binding.json").read_text(encoding="utf-8")
    )
    work.mkdir(parents=True, exist_ok=True)
    for f in (root / "programs" / name).iterdir():
        if f.is_file() and f.suffix.lower() not in (".md", ".json"):
            shutil.copy(f, work / f.name)
    keep = json.loads(_binding_json(orig))
    keep["notes"] = data.get("notes", keep.get("notes", ""))
    keep["program"] = orig.program.name
    (work / "binding.json").write_text(json.dumps(keep, indent=2) + "\n")
    return prove.target(orig.binding, work / orig.program.name, [work, *orig.include])


def _binding_json(t: prove.Target) -> str:
    own = t.program.parent / "binding.json"  # a patch's, written by fix.patched
    if own.exists():
        return own.read_text(encoding="utf-8")
    return (detect.BINDINGS / f"{t.program.stem}.json").read_text(encoding="utf-8")


def names(root: Path = KIT) -> list[str]:
    return sorted(p.name for p in (root / "programs").iterdir() if p.is_dir())


def _lines(path: Path) -> list[str]:
    return [line.rstrip() for line in path.read_text(errors="replace").splitlines()]


def changes(name: str, root: Path = KIT) -> dict[str, list[str]]:
    """Each file of the copy that differs from its original, as a diff."""
    folder = root / "programs" / name
    with tempfile.TemporaryDirectory(prefix="a14d_") as tmp:
        orig = benchmark.target(original_case(name), Path(tmp))
        originals = {p.name: _lines(p) for p in _sources(orig)}
    out = {}
    for f in sorted(folder.iterdir()):
        if not f.is_file() or f.suffix.lower() in (".md", ".json"):
            continue
        mine, theirs = _lines(f), originals.get(f.name, [])
        if mine != theirs:
            out[f.name] = list(
                difflib.unified_diff(theirs, mine, "original", "copy", lineterm="")
            )
    for missing in sorted(set(originals) - {f.name for f in folder.iterdir()}):
        out[missing] = ["deleted"]
    return out


# ------------------------------------------------------------------- draw


def draw(commit: str) -> dict[str, Any]:
    seed = int(commit[:16], 16)
    cases = [benchmark.Case("planted", n) for n in names()]
    out: dict[str, Any] = {"commit": commit, "seed": seed, "sessions": {}}
    out["left out"] = []
    for n, group in enumerate(recheck.deal(cases, seed), 1):
        name = benchmark.session_name(n)
        out["left out"] += benchmark.write_session(name, group, SESSIONS)
        out["sessions"][name] = [c.id for c in group]
        print(f"{name}: {len(group)} programs", flush=True)
    out["cases"] = [c.to_json() for c in cases]
    return out


# ------------------------------------------------------------------ score


def collect() -> list[dict[str, Any]]:
    drawn = json.loads((OUT / "draw.json").read_text(encoding="utf-8"))
    session_of = {cid: s for s, ids in drawn["sessions"].items() for cid in ids}
    left_out = {r["id"]: r.get("why", "") for r in drawn["left out"]}
    rows = []
    for c in drawn["cases"]:
        if c["id"] in left_out:
            rows.append({**c, "left out": left_out[c["id"]]})
            continue
        name = session_of[c["id"]]
        with tempfile.TemporaryDirectory(prefix="a14c_") as tmp:
            rule = target(c["program"], Path(tmp)).rule
        given = benchmark.session_inputs(name, c["program"], rule, SESSIONS)
        rows.append({**c, "session name": name, "session": given})
    return rows


def label(
    t: prove.Target, orig: prove.Target, mine: list[dict[str, Any]]
) -> dict[str, Any]:
    """The rulebook's label for a changed copy (see the module docstring)."""
    xs = [
        *benchmark.swept(t),
        *benchmark.swept(orig),
        *mine,
        *random_inputs(t.rule, LABEL_RANDOM, zlib.crc32(t.program.stem.encode())),
    ]
    obs, _ = prove.observe(t.build, t.interface, t.rule, xs)
    base_obs, _ = prove.observe(orig.build, orig.interface, orig.rule, xs)
    before = {tuple(o.lines): o for o in base_obs}
    every = some = 0
    for o in obs:
        b = before.get(tuple(o.lines))
        if not benchmark._judged(o) or b is None or not benchmark._judged(b):
            continue
        if t.rule.breaks_every_reading(o.x, o.outputs):
            every += not t.rule.breaks_every_reading(b.x, b.outputs)
        elif t.rule.broken(o.x, o.outputs):
            some += not t.rule.broken(b.x, b.outputs)
    kind = (
        "violating" if every else "depends on reading" if some else "conformant change"
    )
    return {
        "label": kind,
        "label runs": len({tuple(o.lines) for o in obs}),
        "breaks every reading": every,
        "breaks some readings": some,
    }


def score_case(row: dict[str, Any]) -> dict[str, Any]:
    """Detection first, the comparison with the original after."""
    case = benchmark.case_from_json(row)
    out: dict[str, Any] = {}
    with tempfile.TemporaryDirectory(prefix="a14s_") as tmp:
        try:
            t = benchmark.target(case, Path(tmp) / "copy")
        except (RuntimeError, ValueError) as exc:
            return {"label": "does not compile", "why": str(exc)[:300]}
        orig = benchmark.target(original_case(case.program), Path(tmp) / "orig")
        xs = benchmark.swept(t)
        mine = directed.valid_inputs(t.rule, row["session"]["inputs"])
        out["claude inputs"] = len(mine)
        for arm, inputs, previous in (
            ("sweep", xs, None),
            ("sweep+claude", xs + mine, None),
            ("sweep+claude+bypass", xs + mine, orig),
        ):
            obs, _ = prove.observe(t.build, t.interface, t.rule, inputs)
            found = benchmark._proven(prove.judge(t, obs, previous=previous))
            out[arm] = bool(found)
            if arm == "sweep+claude":
                out["findings"] = [recheck._finding(case, f) for f in found]
        diff = changes(case.program)
        out["changed files"] = sorted(diff)
        out.update(label(t, orig, mine) if diff else {"label": "unchanged"})
    return out


def score() -> list[dict[str, Any]]:
    rows = collect()
    todo = [r for r in rows if "left out" not in r]
    for r, found in benchmark._pool(score_case, todo):
        r.update(found)
        print(
            f"{r['program']:10} {r.get('label', ''):18} sweep {r.get('sweep', 0):d} "
            f"sweep+claude {r.get('sweep+claude', 0):d}",
            flush=True,
        )
    return rows


def gates(rows: list[dict[str, Any]]) -> dict[str, Any]:
    clean = [r for r in rows if r.get("label") in ("unchanged", "conformant change")]
    violating = [r for r in rows if r.get("label") == "violating"]

    def recall(arm: str) -> dict[str, Any]:
        k, n = sum(bool(r.get(arm)) for r in violating), len(violating)
        return {
            "violating": n,
            "found": k,
            "recall": k / n if n else None,
            "interval": list(exact_binomial_interval(k, n)) if n else None,
        }

    alarms = [r["program"] for r in clean if r.get("sweep+claude")]
    main = recall("sweep+claude")
    return {
        "false alarms": {"programs": len(clean), "with findings": alarms},
        "recall": main,
        "pass": {
            "no finding on an unchanged or conformant copy": not alarms,
            "recall": main["recall"] is not None and main["recall"] >= RECALL,
        },
        "reported": {
            "sweep alone": recall("sweep"),
            "with the bypass": recall("sweep+claude+bypass"),
            "bypass alarms": [
                r["program"] for r in clean if r.get("sweep+claude+bypass")
            ],
            "labels": dict(Counter(r.get("label", "left out") for r in rows)),
            "claims": dict(
                Counter(
                    f"{r.get('label')}: {(r['session']['claim'] or {}).get('claim', 'none')}"
                    for r in rows
                    if "session" in r
                )
            ),
        },
    }


def _sessions() -> list[str]:
    drawn = json.loads((OUT / "draw.json").read_text(encoding="utf-8"))
    return sorted(drawn["sessions"])


def report(rows: list[dict[str, Any]], g: dict[str, Any]) -> str:
    out = ["# A14: drift planted by the user, found blind", ""]
    out += [f"- **{k}:** {'pass' if v else 'FAIL'}" for k, v in g["pass"].items()]
    out += ["", "```json", json.dumps(g, indent=1, default=str), "```", ""]
    out += [
        "| Program | Changed | Label | Claim | Sweep | Sweep + Claude | With bypass |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        claim = (r.get("session", {}).get("claim") or {}).get("claim", "none")
        out.append(
            f"| {r['program']} | {', '.join(r.get('changed files', [])) or '-'} | "
            f"{r.get('label', r.get('left out', ''))} | {claim} | {r.get('sweep', '')} | "
            f"{r.get('sweep+claude', '')} | {r.get('sweep+claude+bypass', '')} |"
        )
    return "\n".join(out) + "\n"


def archive(rows: list[dict[str, Any]]) -> None:
    """The sessions, and every changed copy with its diff."""
    recheck.archive(_sessions(), OUT, SESSIONS)
    for r in rows:
        if not r.get("changed files"):
            continue
        dest = OUT / "copies" / r["program"]
        dest.mkdir(parents=True, exist_ok=True)
        diff = changes(r["program"])
        for name, lines in diff.items():
            src = KIT / "programs" / r["program"] / name
            if src.exists():
                shutil.copy(src, dest / name)
            (dest / f"{name}.diff").write_text("\n".join(lines) + "\n")


def main(argv: list[str]) -> int:
    step = argv[0] if argv else ""
    if step == "kit":
        found = kit()
        print(f"{KIT}: {len(found)} programs")
        return 0
    OUT.mkdir(exist_ok=True)
    if step == "draw" and len(argv) == 2:
        (OUT / "draw.json").write_text(json.dumps(draw(argv[1]), indent=1) + "\n")
        return 0
    if step == "score":
        rows = score()
        (OUT / "scores.json").write_text(json.dumps(rows, indent=1, default=str) + "\n")
        g = gates(rows)
        g["reported"]["cost (USD)"] = round(
            sum(recheck.cost(s, SESSIONS) for s in _sessions()), 2
        )
        (OUT / "results.md").write_text(report(rows, g))
        return 0
    if step == "archive":
        archive(json.loads((OUT / "scores.json").read_text(encoding="utf-8")))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
