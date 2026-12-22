"""From an uploaded document to a regulation pack.

Each step writes into the pack's folder, so a person can stop and look:

1. ``new``: copy the document, pin its hash, split it into paragraphs.
2. ``sort``: a session marks every clause checkable by running a program,
   not checkable, or unsure, with a verbatim quote and a reason.
3. ``draft``: a session groups checkable clauses into rules and names each
   rule's inputs and outputs. It states no thresholds.
4. ``encode``: two sessions, which cannot see each other, write the rules
   for that interface. Every reasonable reading is kept.
5. ``review``: the two are compared at their boundaries, and ``review.md``
   shows a person each clause beside worked cases and the disagreements.
6. ``settle`` records which encoding a person chose. Where neither is right,
   ``correct`` records what the text means, and ``encode --only`` writes both
   again with that ruling. ``packs approve`` signs a rule off.

Until somebody settles a disagreement both encodings stay: a program breaks
the rule only if it breaks every reading of both. Until somebody approves the
rule it proves nothing.

A session is ``claude -p`` in an empty folder outside the repository, with
file tools only. It sends the document's text to Claude, so ``sort``,
``draft`` and ``encode`` only prepare the folder and say what they would send
unless ``--send`` is given. What a session returns is checked by code: quotes
must be in the document, every paragraph covered, every rule file must load
and answer its own probes. A failed check goes back to a session once.

    python -m cobol_archaeologist.intake new packs/acme policy.pdf \\
        --title "Acme card policy" --effective 2026-01-01
    python -m cobol_archaeologist.intake sort packs/acme --send
    python -m cobol_archaeologist.intake draft packs/acme --send
    python -m cobol_archaeologist.intake encode packs/acme --send
    python -m cobol_archaeologist.intake review packs/acme
    python -m cobol_archaeologist.intake settle packs/acme <rule-id> --use a \\
        --by NAME --why "..."
    python -m cobol_archaeologist.intake correct packs/acme <rule-id> \\
        --by NAME --note "..."
    python -m cobol_archaeologist.intake encode packs/acme --only <rule-id> --send
    python -m cobol_archaeologist.packs approve packs/acme <rule-id> --by NAME
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cobol_archaeologist import blind, packs
from cobol_archaeologist.packs import Pack
from cobol_archaeologist.rules import Rule

VERDICTS = ("checkable", "not checkable", "unsure")
KINDS = ("int", "amount", "pct", "bool", "enum", "date")
SORT_CHARS = 45_000  # document text per sorting session
PER_SESSION = 10  # rules per drafting or encoding session
MODEL = "claude-opus-5-6"
BUDGET = 8.0  # dollars per session, a stop, not an estimate
PROMPT = "Read TASK.md and do what it says."

# ---------------------------------------------------------------- splitting

_NUMBERED = re.compile(r"^(\d{1,3})\.(?:\s+(.*))?$")
_ANNEX = re.compile(r"^(annex(?:ure)?|appendix|schedule)\b[\s-]*([\w]*)", re.IGNORECASE)
_CONTENTS = re.compile(r"\.{4,}\s*\d+\s*$")


def pages(path: Path) -> list[str]:
    """The text of each page of a PDF; a text file is one page."""
    if Path(path).suffix.lower() == ".pdf":
        import pypdf  # optional: only PDFs need it

        return [page.extract_text() for page in pypdf.PdfReader(path).pages]
    return [Path(path).read_text(encoding="utf-8")]


def split(texts: list[str]) -> list[dict[str, Any]]:
    """The numbered paragraphs of a document, with their pages. A paragraph
    starts where a line holds the next number, so a list inside one does not
    split it; numbering starts again in an annex. Text before paragraph 1 is
    ``front``. A document with no numbers splits at blank lines instead."""
    seen: dict[str, int] = {}
    for text in texts:
        for line in {" ".join(raw.split()) for raw in text.splitlines()}:
            seen[line] = seen.get(line, 0) + 1
    furniture = {s for s, n in seen.items() if len(texts) >= 4 and n > len(texts) / 2}
    out: list[dict[str, Any]] = []
    prefix, last = "", 0

    def start(clause_id: str, page: int) -> None:
        out.append(
            {"clause_id": clause_id, "lines": [], "page_start": page, "page_end": page}
        )

    start("front", 1)
    for number, text in enumerate(texts, 1):
        for raw in text.splitlines():
            line = " ".join(raw.split())
            if (
                not line
                or line.isdigit()
                or line in furniture
                or _CONTENTS.search(line)
            ):
                continue
            annex = _ANNEX.match(line)
            if annex and len(line) < 60 and last:
                label = f"{annex[1]}-{annex[2]}".lower().rstrip("-")
                if f"{label}:" != prefix:
                    prefix, last = f"{label}:", 0
                    start(label, number)
            found = _NUMBERED.match(line)
            if found and int(found[1]) == last + 1:
                last += 1
                start(f"{prefix}{last}", number)
                line = found[2] or ""
            if line:
                out[-1]["lines"].append(line)
                out[-1]["page_end"] = number
    if len(out) < 3:
        blocks = re.split(r"\n\s*\n", "\n".join(texts))
        out = [
            {"clause_id": str(i), "lines": [b], "page_start": None, "page_end": None}
            for i, b in enumerate((b for b in blocks if b.strip()), 1)
        ]
    for p in out:
        p["text"] = " ".join(" ".join(p.pop("lines")).split())
    return [p for p in out if p["text"]]


def paragraphs(path: Path) -> list[dict[str, Any]]:
    """The document's paragraphs. A ``.jsonl`` document is already split: one
    ``{"clause_id", "text"}`` per line."""
    if path.suffix.lower() != ".jsonl":
        return split(pages(path))
    rows = [json.loads(s) for s in path.read_text("utf-8").splitlines() if s.strip()]
    ids = [row["clause_id"] for row in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("two paragraphs of the document share a clause_id")
    return [
        {"clause_id": r["clause_id"], "text": " ".join(r["text"].split())} for r in rows
    ]


def new(folder: Path, document: Path, title: str, effective: str) -> int:
    """Start a pack from ``document``; returns its number of paragraphs."""
    folder, document = Path(folder), Path(document)
    if (folder / "pack.json").exists():
        raise FileExistsError(f"{folder} already holds a pack")
    dt.date.fromisoformat(effective)
    rows = paragraphs(document)
    stem = re.sub(r"[^a-z0-9]+", "-", document.stem.lower()).strip("-")
    for sub in ("sources", "text"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    copy = folder / "sources" / document.name
    shutil.copy(document, copy)
    data = copy.read_bytes()
    entry = {
        "file": document.name,
        "status": "pinned",
        "effective_date": effective,
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
    }
    packs._write(folder / "sources" / "MANIFEST.json", {"entries": [entry]})
    _lines(
        folder / "text" / f"{stem}.jsonl",
        [{"chunk_id": f"{stem}::{row['clause_id']}", **row} for row in rows],
    )
    packs._write(
        folder / "pack.json",
        {
            "id": folder.name,
            "title": title,
            "anchor": effective,
            "documents": {
                stem: {"text": stem, "about": f"{title}, in force from {effective}."}
            },
            "rules": [],
        },
    )
    packs._write(folder / "interface.json", {})
    packs.load.cache_clear()
    return len(rows)


def _lines(path: Path, rows: Iterable[Any]) -> None:
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
        newline="\n",
    )
    packs._jsonl.cache_clear()


# ----------------------------------------------------------------- sessions


@dataclass
class Session:
    folder: Path
    cost: float
    outside: list[str]  # paths it touched outside its folder


def command() -> list[str]:
    """The session: file tools only, its own folder only."""
    claude = shutil.which("claude")
    if claude is None:
        raise FileNotFoundError("the claude command is not on the PATH")
    return [
        claude,
        "-p",
        PROMPT,
        "--restricted",
        "--strict-mcp-config",
        "--tools",
        "Read,Write,Edit,Glob,Grep",
        "--disallowedTools",
        "WebFetch,WebSearch",
        "--permission-mode",
        "acceptEdits",
        "--model",
        MODEL,
        "--effort",
        "high",
        "--max-budget-usd",
        str(BUDGET),
        "--output-format",
        "stream-json",
        "--verbose",
    ]


def messages(transcript: str, kind: str) -> list[dict[str, Any]]:
    out = []
    for line in transcript.splitlines():
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            continue
        if message.get("type") == kind:
            out.append(message)
    return out


def touched(transcript: str) -> list[str]:
    """Every path the session's tools were given."""
    out = []
    for message in messages(transcript, "assistant"):
        for block in message["message"]["content"]:
            if block.get("type") == "tool_use":
                given = block.get("input", {})
                out += [str(given[k]) for k in ("file_path", "path") if given.get(k)]
    return out


def outside(paths: list[str], folder: Path) -> list[str]:
    """The paths outside ``folder``. Claude Code saves a tool result that is too
    long to show in a file of its own; a session may open the ones it made."""
    root = str(Path(folder).resolve()).replace("\\", "/").lower()
    own = f"/.claude/projects/{re.sub(r'[^a-z0-9]', '-', root)}/"
    found = []
    for given in paths:
        path = given.replace("\\", "/")
        if not re.match(r"^([a-z]:)?/", path, re.IGNORECASE):
            path = f"{root}/{path}"
        full = str(Path(path).resolve()).replace("\\", "/").lower()
        if full == root or full.startswith(f"{root}/"):
            continue
        if own in full and "/tool-results/" in full:
            continue
        found.append(given)
    return found


def run_session(folder: Path) -> Session:
    """Run one session in ``folder``. RuntimeError if it fails."""
    log = folder / f"transcript{len(list(folder.glob('transcript*')))}.jsonl"
    done = subprocess.run(
        command(),
        cwd=folder,
        capture_output=True,
        text=True,
        encoding="utf-8",
        stdin=subprocess.DEVNULL,
        timeout=3600,
        check=False,
    )
    log.write_text(done.stdout, encoding="utf-8", newline="\n")
    results = messages(done.stdout, "result")
    if done.returncode or not results or results[-1].get("is_error"):
        why = results[-1].get("result") if results else done.stderr[-500:]
        raise RuntimeError(f"the session in {folder} failed: {why}")
    return Session(
        folder,
        float(results[-1].get("total_cost_usd", 0)),
        outside(touched(done.stdout), folder),
    )


FIX = """

## Fix these first

A check of the files already in this folder found the problems below. Correct
the files, change nothing else, then stop.

"""


def work(
    folders: list[Path],
    check: Callable[[Path], list[str]],
    run: Callable[[Path], Session] = run_session,
) -> float:
    """Run a session in each folder, four at a time, check what it wrote, and
    send it back once if the check fails. Returns the cost. A folder whose
    session already passed is not run again, and one that fails does not stop
    the others, so the same call on the same folders picks up what is left."""

    def passed(folder: Path) -> bool:
        logs = [p.read_text("utf-8") for p in folder.glob("transcript*.jsonl")]
        return (
            bool(logs)
            and not any(outside(touched(log), folder) for log in logs)
            and not check(folder)
        )

    def one(folder: Path) -> float:
        if passed(folder):
            return 0.0
        cost = 0.0
        problems: list[str] = []
        task = (folder / "TASK.md").read_text(encoding="utf-8")
        for _ in range(2):
            session = run(folder)
            cost += session.cost
            if session.outside:
                raise RuntimeError(f"{folder} looked outside: {session.outside[:3]}")
            problems = check(folder)
            if not problems:
                return cost
            listed = "\n".join(f"- {p}" for p in problems[:40])
            (folder / "TASK.md").write_text(task + FIX + listed + "\n", "utf-8")
        raise RuntimeError(f"{folder}: {len(problems)} problems left: {problems[:5]}")

    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(one, folder) for folder in folders]
    failed = [str(e) for job in jobs if (e := job.exception())]
    if failed:
        raise RuntimeError(
            f"{len(failed)} of {len(folders)} sessions failed; run the step again "
            f"with --work {folders[0].parent} to redo only those:\n" + "\n".join(failed)
        )
    return sum(job.result() for job in jobs)


def _desk(work_dir: Path | None, name: str) -> Path:
    """An empty folder for one session, outside the repository."""
    if work_dir is None:
        parent = Path(tempfile.mkdtemp(prefix="intake_"))
        (parent / name).mkdir()
        return parent / name
    folder = Path(work_dir) / name
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _keep(pack: Pack, step: str, folder: Path) -> None:
    """Keep the session's folder, transcript included, in the pack."""
    name, n = f"{step}-{folder.name}", 1
    while (
        to := pack.folder / "sessions" / (name if n == 1 else f"{name}-{n}")
    ).exists():
        n += 1
    shutil.copytree(folder, to, ignore=shutil.ignore_patterns("__pycache__"))


# --------------------------------------------------------------- 2. sorting

SORT = """# Sort the clauses of a regulation

`document.md` holds numbered paragraphs of a regulation. Someone wants to
check software against it by running the software: give a program inputs, look
at its outputs, and see whether a clause was broken.

Go through every paragraph and split it into its separate requirements
(clauses). For each clause decide:

- **checkable**: a single run of a program could show the clause broken. The
  text fixes something a program computes or decides: an amount, a limit, a
  rate, a deadline or period, an order, a list of accepted or refused things,
  or that something must or must not happen when stated conditions hold.
- **not checkable**: it is about conduct, governance, wording, training,
  documents, security practice, a definition that decides nothing, or it
  gives no testable condition or outcome.
- **unsure**: it might be checkable but depends on something the text leaves
  open. Say what.

A definition that fixes a threshold, a formula or a list is checkable. A
clause does not stop being checkable because it has exceptions, because a
person could also do it by hand, or because only some programs do it.

Write `clauses.jsonl`, one JSON object per line, in document order:

    {"paragraph": "12", "item": "(5)", "verdict": "checkable",
     "quote": "...", "reason": "..."}

- `paragraph`: the paragraph's id exactly as in `document.md`.
- `item`: the item inside it, as the text numbers it, or "".
- `quote`: the clause's words, copied exactly, one unbroken passage of at
  least 20 characters. For a checkable clause quote all of it that states the
  condition and the outcome.
- `reason`: one short sentence. For a checkable clause, name the outcome a
  run would show.

Every paragraph needs at least one line. One line can cover a whole paragraph
that is not checkable. Work only from this folder. Then stop.
"""


def _norm(text: str) -> str:
    return re.sub(r"\s+", "", text).lower()


def _document(rows: list[dict[str, Any]]) -> str:
    return "\n".join(f"## {row['clause_id']}\n\n{row['text']}\n" for row in rows)


def batches(rows: list[dict[str, Any]], limit: int) -> list[list[dict[str, Any]]]:
    """Consecutive paragraphs, at most ``limit`` characters a batch."""
    out: list[list[dict[str, Any]]] = [[]]
    for row in rows:
        size = sum(len(r["text"]) for r in out[-1])
        if out[-1] and size + len(row["text"]) > limit:
            out.append([])
        out[-1].append(row)
    return out


def _read_lines(path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    if not path.exists():
        return [], [f"{path.name} is missing"]
    rows, problems = [], []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            problems.append(f"{path.name} line {n}: {exc}")
    return rows, problems


def check_sorted(rows: list[dict[str, Any]], folder: Path) -> list[str]:
    found, problems = _read_lines(folder / "clauses.jsonl")
    texts = {row["clause_id"]: _norm(row["text"]) for row in rows}
    for n, c in enumerate(found, 1):
        where = f"clauses.jsonl entry {n}"
        missing = {"paragraph", "item", "verdict", "quote", "reason"} - set(c)
        if missing:
            problems.append(f"{where}: no {sorted(missing)}")
        elif c["verdict"] not in VERDICTS:
            problems.append(f"{where}: verdict {c['verdict']!r}")
        elif c["paragraph"] not in texts:
            problems.append(f"{where}: no paragraph {c['paragraph']!r}")
        elif _norm(c["quote"]) not in texts[c["paragraph"]]:
            problems.append(
                f"{where}: the quote is not in paragraph {c['paragraph']} word for word"
            )
        elif len(c["quote"]) < min(20, len(texts[c["paragraph"]])):
            problems.append(f"{where}: the quote is too short")
    covered = {c.get("paragraph") for c in found}
    problems += [f"paragraph {p} has no line" for p in texts if p not in covered]
    return problems


def sort(
    pack: Pack,
    send: bool,
    work_dir: Path | None = None,
    run: Callable[[Path], Session] = run_session,
) -> tuple[list[Path], float]:
    [document] = pack.about["documents"]
    parts = batches(pack.text(document), SORT_CHARS)
    folders = []
    for i, rows in enumerate(parts, 1):
        folder = _desk(work_dir, f"sort{i}")
        (folder / "TASK.md").write_text(SORT, encoding="utf-8")
        (folder / "document.md").write_text(_document(rows), encoding="utf-8")
        folders.append(folder)
    if not send:
        return folders, 0.0
    of = dict(zip(folders, parts, strict=True))
    cost = work(folders, lambda f: check_sorted(of[f], f), run)
    count: dict[str, int] = {}
    out = []
    for folder in folders:
        for c in _read_lines(folder / "clauses.jsonl")[0]:
            count[c["paragraph"]] = count.get(c["paragraph"], 0) + 1
            out.append({"id": f"{c['paragraph']}#{count[c['paragraph']]}", **c})
        _keep(pack, "sort", folder)
    _lines(pack.folder / "sorted.jsonl", out)
    return folders, cost


def clauses(pack: Pack) -> list[dict[str, Any]]:
    path = pack.folder / "sorted.jsonl"
    if not path.exists():
        raise FileNotFoundError("sort the clauses first")
    return packs._jsonl(path)


# -------------------------------------------------------------- 3. drafting

DRAFT = """# Name the inputs and outputs of rules

`clauses.json` lists clauses of a regulation that a run of a program could
break. `document.md` holds the paragraphs they come from and the ones around
them. Two other people will each write every rule as code, without seeing
each other. They need the same names to be compared. You choose the names;
you do not write the rules.

Group the clauses into rules and write `interface.json`:

    {
      "late-fee": {
        "clauses": ["23#5"],
        "paragraphs": ["5", "23"],
        "inputs": {
          "due_date": {"kind": "date", "meaning": "Day the payment was due."},
          "paid": {"kind": "amount", "meaning": "Amount paid by then."}
        },
        "outputs": {
          "fee": {"kind": "amount", "meaning": "Late fee the program charges."}
        }
      }
    }

- **One rule per decision** a program makes. Join clauses only if they decide
  the same output. Rule ids are short, lower case, with hyphens.
- **Inputs** are the facts the text makes the outcome depend on, as a program
  would hold them, in the text's own terms. Include every condition,
  exception and proviso as an input. Where the text counts days or months
  between two events, take the two dates, not a count, unless the text counts
  something dates do not give (working days, billing cycles).
- **Outputs** are what the program did or computed, not whether it was right.
- `kind` is int, amount (money), pct, bool, enum or date. An enum also has
  `"values": [...]`.
- **Meanings are neutral.** Say what the value is. Never say what the text
  requires, and never repeat a threshold, period, rate or list from it: the
  two people must find those themselves. An enum of things the text accepts or
  refuses mixes both and does not say which is which.
- An input or output that can be missing says so in its meaning: "absent if
  there was none".
- `paragraphs`: every paragraph somebody needs to read to write the rule,
  including definitions.

If a clause cannot be a rule after all, leave it out and list it in
`left_out.json`: `{"<clause id>": "why"}`. Every clause in `clauses.json` must
be in one file or the other. Work only from this folder. Then stop.
"""


def check_draft(wanted: set[str], ids: set[str], folder: Path) -> list[str]:
    try:
        spec = json.loads((folder / "interface.json").read_text(encoding="utf-8"))
        left = folder / "left_out.json"
        out = json.loads(left.read_text(encoding="utf-8")) if left.exists() else {}
    except (OSError, json.JSONDecodeError) as exc:
        return [f"interface.json or left_out.json: {exc}"]
    problems = []
    used: set[str] = set(out)
    for rule_id, entry in spec.items():
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", rule_id):
            problems.append(f"{rule_id}: not a lower-case id with hyphens")
        used |= set(entry.get("clauses", []))
        for p in entry.get("paragraphs", []):
            if p not in ids:
                problems.append(f"{rule_id}: no paragraph {p!r}")
        if not entry.get("clauses") or not entry.get("paragraphs"):
            problems.append(f"{rule_id}: clauses and paragraphs must not be empty")
        for side in ("inputs", "outputs"):
            if not entry.get(side):
                problems.append(f"{rule_id}: no {side}")
            for name, var in entry.get(side, {}).items():
                if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
                    problems.append(f"{rule_id}.{name}: not a lower-case name")
                if var.get("kind") not in KINDS or not var.get("meaning"):
                    problems.append(f"{rule_id}.{name}: needs a kind and a meaning")
                if (var.get("kind") == "enum") != bool(var.get("values")):
                    problems.append(f"{rule_id}.{name}: values are for an enum only")
    problems += [f"clause {c} is in neither file" for c in sorted(wanted - used)]
    problems += [f"there is no clause {c}" for c in sorted(used - wanted)]
    return problems


def draft(
    pack: Pack,
    send: bool,
    only: list[str] | None = None,
    work_dir: Path | None = None,
    run: Callable[[Path], Session] = run_session,
) -> tuple[list[Path], float]:
    """Draft the interface of every checkable clause, or of ``only`` some."""
    [document] = pack.about["documents"]
    rows = pack.text(document)
    found = {c["id"]: c for c in clauses(pack)}
    chosen = only or [i for i, c in found.items() if c["verdict"] == "checkable"]
    unknown = [i for i in chosen if i not in found]
    if unknown:
        raise ValueError(f"no such clauses: {unknown}")
    order = {row["clause_id"]: n for n, row in enumerate(rows)}
    chosen.sort(key=lambda i: (order[found[i]["paragraph"]], i))
    size = 2 * PER_SESSION  # several clauses usually make one rule
    parts = [chosen[i : i + size] for i in range(0, len(chosen), size)]
    folders = []
    for i, part in enumerate(parts, 1):
        folder = _desk(work_dir, f"draft{i}")
        near: set[int] = set()
        for c in part:
            n = order[found[c]["paragraph"]]
            near |= set(range(max(n - 1, 0), min(n + 2, len(rows))))
        near |= {n for n, r in enumerate(rows) if _defines(r)}
        shown = [rows[n] for n in sorted(near)]
        (folder / "TASK.md").write_text(DRAFT, encoding="utf-8")
        (folder / "document.md").write_text(_document(shown), encoding="utf-8")
        packs._write(
            folder / "clauses.json",
            {c: {k: found[c][k] for k in ("paragraph", "item", "quote")} for c in part},
        )
        folders.append(folder)
    if not send:
        return folders, 0.0
    of = dict(zip(folders, parts, strict=True))
    ids = set(order)
    cost = work(folders, lambda f: check_draft(set(of[f]), ids, f), run)
    spec: dict[str, Any] = {}
    left: dict[str, str] = {}
    for folder in folders:
        for rule_id, entry in json.loads(
            (folder / "interface.json").read_text(encoding="utf-8")
        ).items():
            name, n = rule_id, 2
            while name in spec:
                name, n = f"{rule_id}-{n}", n + 1
            spec[name] = entry
        if (folder / "left_out.json").exists():
            left |= json.loads((folder / "left_out.json").read_text(encoding="utf-8"))
        _keep(pack, "draft", folder)
    packs._write(pack.folder / "interface.json", spec)
    packs._write(pack.folder / "left_out.json", left)
    packs._write(
        pack.folder / "excerpts.json",
        {
            rule_id: [
                {"doc": document, "chunk": f"{document}::{p}"}
                for p in sorted(entry["paragraphs"], key=order.__getitem__)
            ]
            for rule_id, entry in spec.items()
        },
    )
    packs.load.cache_clear()
    return folders, cost


def _defines(row: dict[str, Any]) -> bool:
    """A definitions paragraph, short enough to send along with any clause."""
    return bool(
        re.search(
            r"\bdefinitions?\b|shall (have the )?mean", row["text"][:400], re.IGNORECASE
        )
    )


# -------------------------------------------------------------- 4. encoding

ENCODE = """# Encode rules from a regulation

You are writing a regulation's rules as executable Python, so that a
program's outputs can be checked against them. Work only from the files in
this folder. There is no other information to find: no web, no repository.

## The files

- `documents.md`: the document the texts come from and its date.
- `sources/<rule-id>.md`: the clauses to encode, then the paragraphs they
  come from. Encode the clauses listed; the rest is context.
- `interface.json`: for each rule, its inputs and outputs (name, kind,
  meaning). These are fixed: use exactly these names, kinds and values.
- `rulekit.py`: the template. Import from it; do not change it.

## What to write

For each rule, `rules/<rule-id>.py`, defining `VERSIONS: list[Rule]` with one
version. Start it with `from rulekit import ...`. It may import only rulekit
and the standard modules calendar, collections, dataclasses, datetime,
decimal, fractions, functools, itertools, math and typing.

Write `gaps.json` alongside: `{"<rule-id>": ["..."]}`, every condition or
requirement in the text that the interface has no input or output for, each
in one sentence. Give an empty list where there is none.

For each rule:

- `id` is the rule id, `record` its first clause id, `cite` your citation of
  the paragraph, `effective` the date in `documents.md`.
- `inputs` and `outputs`: from `interface.json`.
- `readings`: each reasonable reading of the text as a separate reading: a
  function from inputs to `{output: Allowed}`. Where the text is ambiguous
  (how a period is counted, whether a limit is itself allowed, what a phrase
  covers, how an amount is rounded), encode every reasonable reading. Name a
  reading by what it takes the text to mean. An output a reading does not
  constrain is left out, or given `ANYTHING`.
- Rules are one-sided. Constrain only what the text requires or forbids. An
  outcome kinder to the customer than the text demands is allowed, and so is
  an outcome the text says nothing about.
- `probes`: a function returning inputs at every decision boundary, on both
  sides of each threshold, with every input present. At least 6.
- `valid`: False for inputs that are impossible together (default: all are
  possible).
- `invariant_to` and `invariant_outputs`: inputs the text says an output must
  not depend on, and which outputs.
- `source`: "primary". Other fields are optional.

Values: ints are `int`; amounts and percentages `decimal.Decimal` (15 means
15%); dates `datetime.date`; bools `bool`; enums the strings listed. An input
whose meaning says it can be absent or empty is `None` then; never leave it
out.

When the files are written, read them back once for errors: they will be
imported and run as they stand. Then stop.
"""


def kinds_fit(value: Any, var: dict[str, Any]) -> bool:
    from decimal import Decimal

    kind = var["kind"]
    if kind == "bool":
        return isinstance(value, bool)
    if kind == "int":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "date":
        return isinstance(value, dt.date)
    if kind == "enum":
        return value in var["values"]
    return isinstance(value, Decimal)


def can_be_absent(var: dict[str, Any]) -> bool:
    return bool(re.search(r"\b(absent|empty)\b", var["meaning"], re.IGNORECASE))


def check_rule(rule_id: str, spec: dict[str, Any], rule: Rule) -> list[str]:
    """Whether an encoded rule fits its interface and answers its probes."""
    problems = []
    if rule.id != rule_id:
        problems.append(f"id is {rule.id!r}")
    if {v.name: v.kind for v in rule.inputs} != {
        k: v["kind"] for k, v in spec["inputs"].items()
    }:
        problems.append("inputs do not match interface.json")
    if set(rule.outputs) != set(spec["outputs"]):
        problems.append("outputs do not match interface.json")
    if not rule.readings:
        problems.append("no readings")
    if problems:
        return problems
    try:
        probes = rule.probes()
        for x in probes:
            if set(x) != set(spec["inputs"]):
                return [f"probe {x} does not give exactly the inputs"]
            wrong = [
                k
                for k, v in x.items()
                if not kinds_fit(v, spec["inputs"][k])
                and not (v is None and can_be_absent(spec["inputs"][k]))
            ]
            if wrong:
                return [f"probe {x}: {wrong} not of the interface's kind"]
            if rule.valid(x):
                for name, reading in rule.readings.items():
                    extra = set(reading(x)) - set(spec["outputs"])
                    if extra:
                        return [f"reading {name!r} constrains unknown {sorted(extra)}"]
    except Exception as exc:  # noqa: BLE001
        return [f"{type(exc).__name__}: {exc}"]
    if sum(bool(rule.valid(x)) for x in probes) < 6:
        problems.append("fewer than 6 valid probes")
    return problems


def check_encoded(spec: dict[str, Any], folder: Path) -> list[str]:
    problems = []
    for rule_id, entry in spec.items():
        path = folder / "rules" / f"{rule_id}.py"
        if not path.exists():
            problems.append(f"rules/{rule_id}.py is missing")
            continue
        try:
            versions = packs.run_file(path, packs.KIT).VERSIONS
        except Exception as exc:  # noqa: BLE001
            problems.append(f"rules/{rule_id}.py: {type(exc).__name__}: {exc}")
            continue
        if len(versions) != 1:
            problems.append(f"rules/{rule_id}.py: {len(versions)} versions, not 1")
            continue
        problems += [
            f"rules/{rule_id}.py: {p}" for p in check_rule(rule_id, entry, versions[0])
        ]
    try:
        gaps = json.loads((folder / "gaps.json").read_text(encoding="utf-8"))
        problems += [f"gaps.json: no {r}" for r in spec if r not in gaps]
    except (OSError, json.JSONDecodeError) as exc:
        problems.append(f"gaps.json: {exc}")
    return problems


def encode(
    pack: Pack,
    send: bool,
    work_dir: Path | None = None,
    run: Callable[[Path], Session] = run_session,
    only: list[str] | None = None,
) -> tuple[list[Path], float]:
    """Two encodings of every rule, or of ``only`` some, in sessions that
    share nothing. A new encoding voids the choice made between the old."""
    if not pack.interface:
        raise ValueError("draft the interface first")
    found = {c["id"]: c for c in clauses(pack)}
    rulings = packs._json(pack.folder / "corrections.json", {})
    ids = only or list(pack.interface)
    unknown = [i for i in ids if i not in pack.interface]
    if unknown:
        raise ValueError(f"no such rules: {unknown}")
    parts = [ids[i : i + PER_SESSION] for i in range(0, len(ids), PER_SESSION)]
    jobs: dict[Path, tuple[str, dict[str, Any]]] = {}
    for side in packs.SIDES:
        for i, part in enumerate(parts, 1):
            folder = _desk(work_dir, f"encode-{side}{i}")
            (folder / "sources").mkdir(exist_ok=True)
            (folder / "rules").mkdir(exist_ok=True)
            spec = {}
            for rule_id in part:
                entry = pack.interface[rule_id]
                spec[rule_id] = {k: entry[k] for k in ("inputs", "outputs")}
                out = [f"# {rule_id}", "", "Clauses to encode:", ""]
                for c in entry["clauses"]:
                    clause = found[c]
                    out.append(
                        f"- `{c}`, paragraph {clause['paragraph']}"
                        f"{clause['item']}: {clause['quote']}"
                    )
                if rule_id in rulings:
                    out += ["", "Rulings that settle what the text means here:", ""]
                    out += [f"- {ruling['note']}" for ruling in rulings[rule_id]]
                for excerpt in pack.excerpts[rule_id]:
                    name = excerpt["chunk"].split("::", 1)[1]
                    out += ["", f"## Paragraph {name}", "", pack.paragraph(excerpt)]
                source = folder / "sources" / f"{rule_id}.md"
                text = "\n".join(out) + "\n"
                if source.exists() and source.read_text("utf-8") != text:
                    # What an earlier session here was given has changed.
                    for log in folder.glob("transcript*.jsonl"):
                        log.unlink()
                source.write_text(text, encoding="utf-8")
            packs._write(folder / "interface.json", spec)
            (folder / "documents.md").write_text(
                "\n".join(f"- {d['about']}" for d in pack.about["documents"].values())
                + "\n",
                encoding="utf-8",
            )
            (folder / "rulekit.py").write_text(blind._kit(), encoding="utf-8")
            (folder / "TASK.md").write_text(ENCODE, encoding="utf-8")
            jobs[folder] = (side, spec)
    if not send:
        return list(jobs), 0.0
    cost = work(list(jobs), lambda f: check_encoded(jobs[f][1], f), run)
    gaps = packs._json(pack.folder / "gaps.json", {})
    for folder, (side, spec) in jobs.items():
        said = json.loads((folder / "gaps.json").read_text(encoding="utf-8"))
        for rule_id in spec:
            to = pack.folder / "rules" / rule_id
            to.mkdir(parents=True, exist_ok=True)
            shutil.copy(folder / "rules" / f"{rule_id}.py", to / f"{side}.py")
            gaps.setdefault(rule_id, {})[side] = said[rule_id]
        _keep(pack, "encode", folder)
    packs._write(pack.folder / "gaps.json", gaps)
    encoded = {*pack.about["rules"], *ids}
    packs._write(
        pack.folder / "pack.json",
        {**pack.about, "rules": [i for i in pack.interface if i in encoded]},
    )
    chosen = packs._json(pack.folder / "decisions.json", {})
    if set(chosen) & set(ids):
        kept = {k: v for k, v in chosen.items() if k not in ids}
        packs._write(pack.folder / "decisions.json", kept)
    packs.load.cache_clear()
    return list(jobs), cost


# ---------------------------------------------------------------- 5. review


def disagreements(pack: Pack, rule_id: str) -> list[blind.Disagreement]:
    """Where the two encodings of a rule differ, in the reviewer's words."""
    a, b = (packs.encoding(pack, rule_id, side) for side in packs.SIDES)
    return blind.compare_rule(rule_id, [a], [b], pack)


def cases(rule: Rule, most: int = 10) -> list[tuple[dict[str, Any], dict[str, str]]]:
    """Worked cases for a person: valid probes, two for each distinct thing
    the rule can require, with what every reading then allows."""
    shown: dict[str, int] = {}
    out = []
    for x in rule.probes():
        if not rule.valid(x):
            continue
        says = {}
        for output in rule.outputs:
            texts = sorted({_plain(t) for t in _allowed(rule, x, output)})
            says[output] = " or ".join(texts)
        key = json.dumps(says, sort_keys=True)
        if shown.get(key, 0) < 2:
            shown[key] = shown.get(key, 0) + 1
            out.append((x, says))
    return out[:most]


def _plain(text: str | None) -> str:
    words = {"<= ": "at most ", ">= ": "at least ", "= ": "must be "}
    for sign, word in words.items():
        if text and text.startswith(sign):
            return word + text.removeprefix(sign)
    return text or "anything"


def _allowed(rule: Rule, x: dict[str, Any], output: str) -> list[str | None]:
    out = []
    for reading in rule.readings.values():
        allowed = reading(x).get(output)
        out.append(None if allowed is None else allowed.text)
    return out


KIND_WORDS = {
    "every": "Whether an outcome is a proven break",
    "some": "Whether an outcome breaks one of the readings",
    "valid": "Whether an input can happen",
    "invariance": "What the outcome must not depend on",
    "version": "The date it applies from",
    "source": "Whether the source is primary",
    "error": "One of them fails to run",
}


def review(pack: Pack) -> str:
    """The page a person decides from: clauses beside cases, no code."""
    found = {c["id"]: c for c in clauses(pack)}
    gaps = packs._json(pack.folder / "gaps.json", {})
    left = packs._json(pack.folder / "left_out.json", {})
    rulings = packs._json(pack.folder / "corrections.json", {})
    counts = {v: sum(c["verdict"] == v for c in found.values()) for v in VERDICTS}
    differ = {rule_id: disagreements(pack, rule_id) for rule_id in pack.versions}
    out = [
        f"# Review: {pack.about['title']}",
        "",
        f"- Clauses: {', '.join(f'{n} {v}' for v, n in counts.items())}.",
        (
            f"- Rules: {len(pack.versions)}. The two encodings differ on "
            f"{sum(bool(d) for d in differ.values())}."
        ),
        (
            "- Until you choose, both encodings count: a program breaks a rule only "
            "if it breaks every reading of both."
        ),
        "- Until you approve a rule, it proves nothing.",
        "",
    ]
    for rule_id, versions in pack.versions.items():
        entry, rule = pack.interface[rule_id], versions[-1]
        by, choice = pack.approved_by(rule_id), pack.choice(rule_id)
        out += [f"## {rule_id}", ""]
        out.append(f"**{'Approved by ' + by if by else 'Not approved'}.**")
        if choice:
            out.append(f"{choice['by']} chose {choice['use']}: {choice['why']}")
        for ruling in rulings.get(rule_id, []):
            out.append(f"Ruling by {ruling['by']}: {ruling['note']}")
        out.append("")
        for c in entry["clauses"]:
            clause = found[c]
            out += [f"> {clause['quote']}", f"> (para {clause['paragraph']})", ""]
        out += ["| Name | What it is |", "| --- | --- |"]
        for side in ("inputs", "outputs"):
            for name, var in entry[side].items():
                out.append(
                    f"| {name}{'' if side == 'inputs' else ' (outcome)'} "
                    f"| {var['meaning']} |"
                )
        out += ["", '**Cases** ("or" marks readings that differ)', ""]
        names = list(entry["inputs"])
        out.append(f"| {' | '.join(names)} | The rule allows |")
        out.append("| --- " * (len(names) + 1) + "|")
        for x, says in cases(rule):
            allowed = "; ".join(f"{k}: {v}" for k, v in says.items())
            out.append(f"| {' | '.join(str(x[n]) for n in names)} | {allowed} |")
        out.append("")
        if differ[rule_id]:
            out += ["**The two encodings differ**", ""]
            for d in differ[rule_id]:
                detail = d.detail.replace("ours", "A").replace("theirs", "B")
                out.append(f"- {KIND_WORDS[d.kind]}: {detail}.")
                out += [f"  - {e}" for e in d.examples[:3]]
            out.append("")
        said = sorted({g for side in gaps.get(rule_id, {}).values() for g in side})
        if said:
            out += ["**Not covered by this rule**", "", *(f"- {g}" for g in said), ""]
    if left:
        out += ["## Checkable clauses with no rule", ""]
        out += [f"- `{c}` ({found[c]['quote'][:80]}...): {w}" for c, w in left.items()]
        out.append("")
    return "\n".join(out)


def settle(pack: Pack, rule_id: str, use: str, by: str, why: str) -> None:
    """Record which encoding a person chose for a rule."""
    if rule_id not in pack.versions:
        raise ValueError(f"no rule {rule_id}")
    if use not in (*packs.SIDES, "both") or not by.strip() or not why.strip():
        raise ValueError("a choice needs a, b or both, a name and a reason")
    path = pack.folder / "decisions.json"
    rows = packs._json(path, {})
    rows[rule_id] = {
        "use": use,
        "by": by.strip(),
        "on": dt.date.today().isoformat(),
        "why": why.strip(),
    }
    packs._write(path, dict(sorted(rows.items())))
    packs.load.cache_clear()


def correct(pack: Pack, rule_id: str, by: str, note: str) -> None:
    """Record a person's ruling on what a rule's text means, for the next
    encoding of it."""
    if rule_id not in pack.interface:
        raise ValueError(f"no rule {rule_id}")
    if not by.strip() or not note.strip():
        raise ValueError("a ruling needs a name and a note")
    path = pack.folder / "corrections.json"
    rows = packs._json(path, {})
    ruling = {
        "by": by.strip(),
        "on": dt.date.today().isoformat(),
        "note": " ".join(note.split()),
    }
    rows.setdefault(rule_id, []).append(ruling)
    packs._write(path, dict(sorted(rows.items())))


# --------------------------------------------------------------------- main


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cobol_archaeologist.intake")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("new", help="start a pack from a PDF, .txt or .jsonl")
    p.add_argument("pack", type=Path)
    p.add_argument("document", type=Path)
    p.add_argument("--title", required=True)
    p.add_argument("--effective", required=True, help="ISO date it applies from")
    for name in ("sort", "draft", "encode"):
        p = sub.add_parser(name)
        p.add_argument("pack")
        p.add_argument("--send", action="store_true", help="send the text to Claude")
        p.add_argument("--work", type=Path, help="where the sessions' folders go")
        if name == "draft":
            p.add_argument("--only", nargs="+", help="clause ids, not all of them")
        if name == "encode":
            p.add_argument("--only", nargs="+", help="rule ids, not all of them")
    sub.add_parser("review").add_argument("pack")
    p = sub.add_parser("settle")
    p.add_argument("pack")
    p.add_argument("rule")
    p.add_argument("--use", required=True, choices=(*packs.SIDES, "both"))
    p.add_argument("--by", required=True)
    p.add_argument("--why", required=True)
    p = sub.add_parser("correct")
    p.add_argument("pack")
    p.add_argument("rule")
    p.add_argument("--by", required=True)
    p.add_argument("--note", required=True)
    args = parser.parse_args(argv)
    if args.command == "new":
        n = new(args.pack, args.document, args.title, args.effective)
        print(f"{args.pack}: {n} paragraphs")
        return 0
    pack = packs.load(args.pack)
    if getattr(args, "send", False) and args.work is None:
        args.work = Path(tempfile.mkdtemp(prefix="intake_"))
    if args.command == "review":
        path = pack.folder / "review.md"
        path.write_text(review(pack), encoding="utf-8", newline="\n")
        print(f"wrote {path}")
        return 0
    if args.command == "settle":
        settle(pack, args.rule, args.use, args.by, args.why)
        return 0
    if args.command == "correct":
        correct(pack, args.rule, args.by, args.note)
        print(f"now run: encode {args.pack} --only {args.rule} --send")
        return 0
    if args.command == "draft":
        folders, cost = draft(pack, args.send, args.only, args.work)
    elif args.command == "encode":
        folders, cost = encode(pack, args.send, args.work, only=args.only)
    else:
        folders, cost = sort(pack, args.send, args.work)
    if args.send:
        print(f"{len(folders)} sessions, ${cost:.2f}")
        return 0
    size = sum(f.stat().st_size for d in folders for f in d.rglob("*") if f.is_file())
    print(
        f"{len(folders)} sessions prepared, {size:,} bytes of text, nothing sent. "
        "Add --send to send it to Claude."
    )
    print("\n".join(f"  {f}" for f in folders))
    return 1


if __name__ == "__main__":
    sys.exit(main())
