"""Regulation packs: one folder per regulator's documents and the rules read
from them.

A pack holds everything a rule rests on:

- ``pack.json``: title, the documents, the rules in order, the anchor date
  (the version a check uses when no date is given), records with no rule and
  why, and whether rules need a person's approval;
- ``sources/`` (the documents, pinned in ``MANIFEST.json``) and ``text/``
  (their paragraphs);
- ``clauses.jsonl``: the clause records the rules encode;
- ``rules/<rule-id>.py``: ``VERSIONS``, the rule's versions by date, built
  from ``rulekit`` (:mod:`rules`); ``rules/common.py`` is shared. A rule from
  :mod:`intake` has two encodings instead, ``rules/<rule-id>/a.py`` and
  ``b.py``, and ``decisions.json`` says which one a person chose;
- ``interface.json``: what each rule's inputs and outputs mean;
- ``excerpts.json``: the paragraphs each rule was read from;
- ``approvals.json``: who approved which rule.

An approval names the hash of what was approved: the rule's code, its
interface and its paragraphs. Change any of them and it no longer counts.
Where a pack requires approval, a rule without one is loaded with ``source``
"unapproved" and gives no proven finding.

A rule file is code, and loading a pack runs it. :func:`check_source` refuses
anything but plain computation (no imports outside a short list, no file,
process or attribute tricks). That stops accidents, not an attacker: review a
pack from someone else before you load it.

    python -m cobol_archaeologist.packs show rbi
    python -m cobol_archaeologist.packs approve <pack> <rule-id> --by NAME
"""

from __future__ import annotations

import argparse
import ast
import builtins
import datetime as dt
import functools
import hashlib
import importlib
import json
import sys
import types
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from cobol_archaeologist import rules as rulekit
from cobol_archaeologist.rules import Rule, chain

ROOT = Path(__file__).resolve().parents[2]
PACKS = ROOT / "packs"
KIT = {"rulekit": rulekit}
SIDES = ("a", "b")  # the two encodings of a rule from intake

# ------------------------------------------------------------ rule sources

IMPORTS = {
    "__future__",
    "calendar",
    "collections",
    "collections.abc",
    "common",
    "dataclasses",
    "datetime",
    "decimal",
    "fractions",
    "functools",
    "itertools",
    "math",
    "rulekit",
    "typing",
}
FORBIDDEN = {
    "breakpoint",
    "compile",
    "delattr",
    "eval",
    "exec",
    "getattr",
    "globals",
    "input",
    "locals",
    "open",
    "setattr",
    "vars",
}


def check_source(text: str, name: str) -> None:
    """ValueError if a rule file does more than compute."""

    def refuse(node: ast.AST, what: str) -> None:
        raise ValueError(f"{name}:{getattr(node, 'lineno', 0)}: {what} is not allowed")

    for node in ast.walk(ast.parse(text, name)):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name not in IMPORTS:
                    refuse(node, f"import {alias.name}")
        elif isinstance(node, ast.ImportFrom):
            if node.level or node.module not in IMPORTS:
                refuse(node, f"import from {node.module}")
        elif isinstance(node, ast.Name):
            if node.id in FORBIDDEN or node.id.startswith("__"):
                refuse(node, node.id)
        elif isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            refuse(node, f".{node.attr}")


def run_file(path: Path, modules: dict[str, Any]) -> types.ModuleType:
    """The module at ``path``, checked, then run with its own ``import``: the
    allowed standard modules and ``modules``, nothing else. Nothing global
    changes, so threads can load packs side by side."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    check_source(text, path.name)

    def import_(name, globals=None, locals=None, fromlist=(), level=0):
        if name in modules:
            return modules[name]
        if level or name not in IMPORTS:
            raise ImportError(f"{path.name}: import of {name} is not allowed")
        return importlib.__import__(name, globals, locals, fromlist, level)

    module = types.ModuleType("pack_rule")
    module.__file__ = str(path)
    allowed = {k: v for k, v in vars(builtins).items() if k not in FORBIDDEN}
    module.__dict__["__builtins__"] = {**allowed, "__import__": import_}
    exec(compile(text, str(path), "exec"), module.__dict__)  # noqa: S102
    return module


# -------------------------------------------------------------------- packs


def _json(path: Path, default: Any = None) -> Any:
    if not path.exists() and default is not None:
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, data: Any) -> None:
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )


@dataclass(frozen=True)
class Pack:
    folder: Path
    about: dict[str, Any]  # pack.json
    interface: dict[str, dict[str, Any]] = field(repr=False)
    excerpts: dict[str, list[dict[str, str]]] = field(repr=False)
    versions: dict[str, list[Rule]] = field(repr=False)

    @property
    def id(self) -> str:
        return self.about["id"]

    @property
    def anchor(self) -> str:
        return self.about["anchor"]

    @functools.cached_property
    def rules(self) -> dict[str, Rule]:
        """Each rule's version in force on the anchor date."""
        return {rule_id: self.rule(rule_id) for rule_id in self.versions}

    def rule(self, rule_id: str, on: str | None = None) -> Rule:
        """The version of ``rule_id`` in force on ``on`` (ISO date), or on
        the anchor date. LookupError before its first known version."""
        on = on or self.anchor
        for version in self.versions[rule_id]:
            if version.in_force(on):
                return version
        raise LookupError(f"no version of {rule_id} known on {on}")

    def clauses(self) -> list[dict[str, Any]]:
        """The clause records."""
        return _jsonl(self.folder / "clauses.jsonl")

    def text(self, document: str) -> list[dict[str, Any]]:
        """The paragraphs of one of the pack's documents."""
        stem = self.about["documents"][document]["text"]
        return _jsonl(self.folder / "text" / f"{stem}.jsonl")

    def paragraph(self, excerpt: dict[str, str]) -> str:
        """The one paragraph an excerpt names: by chunk id, and by ``find``
        where several share it. Anything but one match is an error."""
        find = excerpt.get("find", "")
        found = [
            c
            for c in self.text(excerpt["doc"])
            if c["chunk_id"] == excerpt["chunk"] and find in c["text"]
        ]
        if len(found) != 1:
            raise LookupError(
                f"{excerpt['chunk']} find={find!r}: {len(found)} chunks match"
            )
        return found[0]["text"].strip()

    def rule_file(self, rule_id: str) -> Path:
        return self.folder / "rules" / f"{rule_id}.py"

    def rule_files(self, rule_id: str) -> list[Path]:
        """The rule's one file, or its two encodings."""
        one = self.rule_file(rule_id)
        both = [self.folder / "rules" / rule_id / f"{side}.py" for side in SIDES]
        return [one] if one.exists() else both

    def choice(self, rule_id: str) -> dict[str, str] | None:
        """The encoding a person chose, with their name and reason."""
        return _json(self.folder / "decisions.json", {}).get(rule_id)

    # ------------------------------------------------------------ approval

    @property
    def needs_approval(self) -> bool:
        """Yes unless ``pack.json`` says no and gives the reason."""
        approval = self.about.get("approval", {})
        return approval.get("required") is not False or not approval.get("why")

    def digest(self, rule_id: str) -> str:
        """What an approval of ``rule_id`` covers, as one hash."""
        parts = {
            "rule": [p.read_text("utf-8") for p in self.rule_files(rule_id)],
            "choice": self.choice(rule_id),
            "common": _text(self.folder / "rules" / "common.py"),
            "interface": self.interface[rule_id],
            "paragraphs": [
                [e, self.paragraph(e)] for e in self.excerpts.get(rule_id, [])
            ],
        }
        text = json.dumps(parts, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def approved_by(self, rule_id: str) -> str | None:
        """Who approved the rule as it is now, and when; None if nobody has."""
        a = _json(self.folder / "approvals.json", {}).get(rule_id) or {}
        if a.get("by") and a.get("on") and a.get("sha256") == self.digest(rule_id):
            return f"{a['by']}, {a['on']}"
        return None

    def approve(self, rule_id: str, by: str, on: str | None = None) -> None:
        if not by.strip():
            raise ValueError("an approval needs a name")
        path = self.folder / "approvals.json"
        rows = _json(path, {})
        rows[rule_id] = {
            "by": by.strip(),
            "on": on or dt.date.today().isoformat(),
            "sha256": self.digest(rule_id),
        }
        _write(path, dict(sorted(rows.items())))
        load.cache_clear()


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


@functools.cache
def _jsonl(path: Path) -> list[dict[str, Any]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def find(pack: str | Path) -> Path:
    """A pack's folder, from its id in ``packs/`` or a path to it."""
    for folder in (PACKS / str(pack), Path(pack)):
        if (folder / "pack.json").is_file():
            return folder.resolve()
    raise FileNotFoundError(f"no regulation pack {pack}: no pack.json there")


def encoding(pack: Pack, rule_id: str, side: str) -> Rule:
    """One of the two encodings of a rule from :mod:`intake`."""
    path = pack.folder / "rules" / rule_id / f"{side}.py"
    [version] = run_file(path, KIT).VERSIONS
    return chain([version])[0]


def merge(a: Rule, b: Rule) -> Rule:
    """Both encodings as one rule: every reading of each, so an output breaks
    it only if it breaks both. An input counts only if both call it possible,
    and an output must not depend on an input only if both say so."""

    def named(rule_: Rule, side: str) -> dict[str, Any]:
        return {f"{side}: {k}": v for k, v in rule_.readings.items()}

    def probes() -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for x in [*a.probes(), *b.probes()]:
            if x not in out:
                out.append(x)
        return out

    outputs = [set(r.invariant_outputs or r.outputs) for r in (a, b)]
    fixed = outputs[0] & outputs[1]
    invariant = tuple(i for i in a.invariant_to if i in b.invariant_to and fixed)
    return replace(
        a,
        readings={**named(a, "A"), **named(b, "B")},
        probes=probes,
        valid=lambda x: a.valid(x) and b.valid(x),
        invariant_to=invariant,
        invariant_outputs=tuple(sorted(fixed)) if invariant else (),
        marks={
            k: tuple(dict.fromkeys([*a.marks.get(k, ()), *b.marks.get(k, ())]))
            for k in {**a.marks, **b.marks}
        },
        edges=tuple(dict.fromkeys([*a.edges, *b.edges])),
        source="primary" if a.source == b.source == "primary" else "secondary",
    )


def _found(pack: Pack, rule_id: str, kit: dict[str, Any]) -> list[Rule]:
    if pack.rule_file(rule_id).exists():
        return run_file(pack.rule_file(rule_id), kit).VERSIONS
    use = (pack.choice(rule_id) or {}).get("use", "both")
    sides = [encoding(pack, rule_id, s) for s in (SIDES if use == "both" else [use])]
    return [merge(*sides)] if len(sides) == 2 else sides


@functools.cache
def load(pack: str | Path = "rbi") -> Pack:
    folder = find(pack)
    about = _json(folder / "pack.json")
    kit = dict(KIT)
    common = folder / "rules" / "common.py"
    if common.exists():
        kit["common"] = run_file(common, kit)
    versions: dict[str, list[Rule]] = {}
    out = Pack(
        folder,
        about,
        _json(folder / "interface.json"),
        _json(folder / "excerpts.json", {}),
        versions,
    )
    for rule_id in about["rules"]:
        found = _found(out, rule_id, kit)
        if {v.id for v in found} != {rule_id}:
            raise ValueError(f"{rule_id}.py holds {sorted({v.id for v in found})}")
        versions[rule_id] = chain(found)
    if out.needs_approval:
        for rule_id, chained in versions.items():
            if out.approved_by(rule_id) is None:
                unapproved = [replace(v, source="unapproved") for v in chained]
                versions[rule_id] = chain(unapproved)
    return out


def rule(rule_id: str, on: str | None = None, pack: str | Path = "rbi") -> Rule:
    return load(pack).rule(rule_id, on)


def rulebook(pack: str | Path = "rbi") -> str:
    """The template and every rule of the pack as one text, for a session to
    read."""
    p = load(pack)
    files = [Path(rulekit.__file__), p.folder / "rules" / "common.py"]
    files += [path for rule_id in p.versions for path in p.rule_files(rule_id)]
    return "\n\n".join(
        f"# ===== {path.name}\n\n{path.read_text(encoding='utf-8')}"
        for path in files
        if path.exists()
    )


# --------------------------------------------------------------------- main


def _show(p: Pack) -> list[str]:
    out = [f"{p.id}: {p.about['title']}", f"{len(p.versions)} rules"]
    if not p.needs_approval:
        out.append(f"approval not required: {p.about['approval']['why']}")
    for rule_id in p.versions:
        try:
            cite = p.rule(rule_id).cite
        except LookupError:
            cite = f"from {p.versions[rule_id][0].effective}"
        by = p.approved_by(rule_id)
        out.append(
            f"  {rule_id}: {cite}; " + (f"approved by {by}" if by else "not approved")
        )
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cobol_archaeologist.packs")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("show").add_argument("pack")
    approve = sub.add_parser("approve")
    approve.add_argument("pack")
    approve.add_argument("rule")
    approve.add_argument("--by", required=True)
    args = parser.parse_args(argv)
    if args.command == "approve":
        load(args.pack).approve(args.rule, args.by)
    print("\n".join(_show(load(args.pack))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
