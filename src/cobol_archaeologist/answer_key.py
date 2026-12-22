"""Worked examples as an answer key for a pack's rules.

Some regulators publish worked examples: facts, and what the rule then
requires or forbids. Neither encoding session sees them. A separate session,
which sees the interface and the regulation but no encoding, writes each
example as a case in the interface's names: the inputs, an outcome, and
whether the regulator says that outcome is allowed or breaks the rule. It
copies the words it relies on, and code checks that they are there.

A rule passes a case if it gives the regulator's answer: an outcome that
breaks the regulation must break every reading of the rule, and an allowed
one must not.

    python -m cobol_archaeologist.answer_key write <pack> <examples.jsonl> --send
    python -m cobol_archaeologist.answer_key score <pack>
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from cobol_archaeologist import intake, packs
from cobol_archaeologist.bind import value_from_json
from cobol_archaeologist.packs import Pack
from cobol_archaeologist.rules import Rule, Var

PER_SESSION = 35  # examples
TASK = """# Turn worked examples into test cases

A regulator published worked examples for its rules. `examples.json` holds
them word for word: `facts` (with `context` where the facts lean on earlier
text) and `outcome`, what the regulator says must, may or may not happen.
`interface.json` names the inputs and outputs of a set of rules;
`regulation.md` is their text. Other people wrote the rules. You do not see
them, and you do not judge them. You only restate the examples.

Write `cases.json`, with every example id once:

    {
      "EX-1": {"cases": [
        {"rule": "late-fee",
         "inputs": {"due_date": "2026-03-10", "paid": "0"},
         "outputs": {"fee": "25.00"},
         "says": "breaks",
         "because": "may not impose a late fee"}
      ]},
      "EX-2": {"skip": "It is about wording, which no rule covers."}
    }

- `inputs`: every input of the rule. Take each from the example. If the
  example does not give one, use the ordinary value that the example takes for
  granted, and only if the outcome does not depend on it.
- `outputs`: the outcome the regulator speaks about. All of the rule's outputs
  that the example settles; leave out the others.
- `says`: "allowed" if the regulator says that outcome is required or
  permitted, "breaks" if it says it is not. Where an example says what must
  happen, write that as an allowed case, and the nearest plain departure from
  it as a case that breaks the rule. Do not invent a departure the example
  does not settle.
- `because`: the words of `outcome` you rely on, copied exactly, at least 15
  characters.
- Skip an example if no rule covers what it settles, or if the interface
  cannot say its facts. Give the reason in one sentence.
- If you notice that an example contradicts itself (a wrong date or sum), skip
  it and say so.

Values: amounts and percentages are strings ("12.50"; 15 means 15%), dates
ISO strings, ints numbers, bools true or false, enums the strings listed. Work
only from this folder. When it is written, read it back once for errors, then
stop.
"""


def _value(var: dict[str, Any], raw: Any) -> Any:
    return value_from_json(Var("", var["kind"], tuple(var.get("values", []))), raw)


def parse(
    entry: dict[str, Any], case: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    """A case's inputs and outputs in the rule's kinds."""
    out = []
    for side in ("inputs", "outputs"):
        out.append({k: _value(entry[side][k], v) for k, v in case[side].items()})
    return out[0], out[1]


def check_cases(
    interface: dict[str, Any], examples: list[dict[str, Any]], folder: Path
) -> list[str]:
    try:
        found = json.loads((folder / "cases.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"cases.json: {exc}"]
    said = {e["id"]: intake._norm(e["outcome"]) for e in examples}
    problems = [f"{i} is missing" for i in said if i not in found]
    problems += [f"there is no example {i}" for i in found if i not in said]
    for i in set(found) & set(said):
        entry = found[i]
        if entry.get("skip"):
            continue
        if not entry.get("cases"):
            problems.append(f"{i}: neither cases nor a reason to skip")
        for case in entry.get("cases", []):
            problems += [f"{i}: {p}" for p in _case(interface, said[i], case)]
    return problems


def _case(interface: dict[str, Any], outcome: str, case: dict[str, Any]) -> list[str]:
    spec = interface.get(case.get("rule"))
    if spec is None:
        return [f"no rule {case.get('rule')!r}"]
    problems = []
    if set(case.get("inputs", {})) != set(spec["inputs"]):
        problems.append(f"inputs must be exactly {sorted(spec['inputs'])}")
    outputs = set(case.get("outputs", {}))
    if not outputs or outputs - set(spec["outputs"]):
        problems.append(f"outputs must be among {sorted(spec['outputs'])}")
    if case.get("says") not in ("allowed", "breaks"):
        problems.append(f"says {case.get('says')!r}")
    because = intake._norm(str(case.get("because", "")))
    if len(because) < 12 or because not in outcome:
        problems.append("`because` is not in the outcome word for word")
    if problems:
        return problems
    try:
        x, y = parse(spec, case)
    except (ValueError, ArithmeticError, TypeError, AttributeError) as exc:
        return [f"{type(exc).__name__}: {exc}"]
    return [
        f"{k} is not {spec[side][k]['kind']}"
        for side, values in (("inputs", x), ("outputs", y))
        for k, v in values.items()
        if not intake.kinds_fit(v, spec[side][k])
    ]


def write(
    pack: Pack,
    examples: list[dict[str, Any]],
    send: bool,
    work_dir: Path | None = None,
    run: Callable[[Path], intake.Session] = intake.run_session,
) -> tuple[list[Path], float]:
    spec = {
        r: {k: entry[k] for k in ("inputs", "outputs")}
        for r, entry in pack.interface.items()
    }
    [document] = pack.about["documents"]
    parts = [
        examples[i : i + PER_SESSION] for i in range(0, len(examples), PER_SESSION)
    ]
    folders = []
    for i, part in enumerate(parts, 1):
        folder = intake._desk(work_dir, f"key{i}")
        (folder / "TASK.md").write_text(TASK, encoding="utf-8")
        (folder / "regulation.md").write_text(
            intake._document(pack.text(document)), encoding="utf-8"
        )
        packs._write(folder / "interface.json", spec)
        packs._write(
            folder / "examples.json",
            [
                {
                    "id": e["id"],
                    "context": e.get("context_facts") or "",
                    "facts": e["facts"],
                    "outcome": e["outcome"],
                }
                for e in part
            ],
        )
        folders.append(folder)
    if not send:
        return folders, 0.0
    of = dict(zip(folders, parts, strict=True))
    cost = intake.work(folders, lambda f: check_cases(spec, of[f], f), run)
    cases: dict[str, Any] = {}
    for folder in folders:
        cases |= json.loads((folder / "cases.json").read_text(encoding="utf-8"))
        intake._keep(pack, "key", folder)
    packs._write(pack.folder / "cases.json", cases)
    return folders, cost


def answers(rule: Rule, x: dict[str, Any], y: dict[str, Any]) -> str:
    """What the rule says of an outcome, in the key's words."""
    if not rule.valid(x):
        return "not judged"
    return "breaks" if rule.breaks_every_reading(x, y) else "allowed"


def score(pack: Pack) -> dict[str, Any]:
    """Every case against each encoding, and against the rule as it stands:
    both merged, or the one a person chose."""
    found = packs._json(pack.folder / "cases.json")
    rows = []
    for example, entry in found.items():
        for case in entry.get("cases", []):
            rule_id = case["rule"]
            x, y = parse(pack.interface[rule_id], case)
            given = {
                side: answers(packs.encoding(pack, rule_id, side), x, y)
                for side in packs.SIDES
            }
            given["standing"] = answers(pack.rule(rule_id), x, y)
            rows.append(
                {"example": example, "rule": rule_id, "says": case["says"], **given}
            )
    differ = {r: bool(intake.disagreements(pack, r)) for r in pack.versions}
    return {
        "rules": len(pack.versions),
        "rules with a case": len({r["rule"] for r in rows}),
        "examples": len(found),
        "examples used": sum(bool(e.get("cases")) for e in found.values()),
        "cases": len(rows),
        "right": {
            who: sum(r[who] == r["says"] for r in rows)
            for who in (*packs.SIDES, "standing")
        },
        "wrong": [
            r for r in rows if any(r[w] != r["says"] for w in ("a", "b", "standing"))
        ],
        "encodings differ on": sorted(r for r, d in differ.items() if d),
        "skipped": {i: e["skip"] for i, e in found.items() if e.get("skip")},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cobol_archaeologist.answer_key")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("write")
    p.add_argument("pack")
    p.add_argument("examples", type=Path)
    p.add_argument("--send", action="store_true", help="send the text to Claude")
    p.add_argument("--work", type=Path)
    sub.add_parser("score").add_argument("pack")
    args = parser.parse_args(argv)
    pack = packs.load(args.pack)
    if args.command == "write":
        if args.send and args.work is None:
            args.work = Path(tempfile.mkdtemp(prefix="intake_"))
        rows = packs._jsonl(args.examples)
        folders, cost = write(pack, rows, args.send, args.work)
        print("\n".join(map(str, folders)), f"${cost:.2f}")
        return 0
    result = score(pack)
    packs._write(pack.folder / "score.json", result)
    print(json.dumps({k: v for k, v in result.items() if k != "skipped"}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
