"""How good is :mod:`intake`? The two RBI Directions of 2025 go through it as
raw PDFs, and what comes out is scored against the RBI pack.

The sessions see neither our rulebook nor our interface. Their rules name
other inputs than ours, so a third session, which sees both interfaces and no
rule, writes the adapter: our inputs as theirs, our outputs as theirs. The
bars, fixed before the run, are in ``docs/tasks/A21.md``.

    python -m cobol_archaeologist.intake_eval select cards
    python -m cobol_archaeologist.intake_eval adapt cards --send
    python -m cobol_archaeologist.intake_eval score
"""

from __future__ import annotations

import argparse
import itertools
import json
import re
import sys
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from cobol_archaeologist import blind, intake, packs, sweep
from cobol_archaeologist.packs import Pack
from cobol_archaeologist.rules import Rule

OUT = packs.ROOT / "data" / "intake"
SETS = {"cards": "cc2025", "kyc": "kyc2025"}  # evaluation pack -> RBI document
POINTS = 600  # inputs tried per rule, probes first


def ours() -> Pack:
    return packs.load("rbi")


def records(name: str) -> dict[str, dict[str, Any]]:
    """Our clause records in the set's document: paragraph, text and rule."""
    pack, document = ours(), SETS[name]
    title = pack.about["documents"][document]["text"]
    rule_of = {versions[-1].record: i for i, versions in pack.versions.items()}
    out = {}
    for row in pack.clauses():
        cards = row["record_id"].startswith("CC-")
        if cards != (name == "cards"):
            continue
        clause_id = row["clause"]["clause_id"]
        rule_id = rule_of.get(row["record_id"])
        if rule_id:
            here = [e for e in pack.excerpts[rule_id] if e["doc"] == document]
            # The paragraph that states the rule, not the ones around it.
            own = [e for e in here if e["chunk"].endswith(f"::{clause_id}")]
            texts = [pack.paragraph(e) for e in own or here]
        else:
            texts = [
                c["text"] for c in pack.text(document) if c["clause_id"] == clause_id
            ]
        if not texts:
            raise LookupError(f"{row['record_id']}: no text in {title}")
        out[row["record_id"]] = {
            "paragraph": re.match(r"\d+", clause_id)[0],
            "rule": rule_id,
            "texts": texts,
        }
    return out


def overlaps(quote: str, text: str) -> bool:
    """Whether a quoted clause and one of our excerpts share a passage: 40
    characters without spaces, or most of the shorter one."""
    a, b = intake._norm(quote), intake._norm(text)
    found = SequenceMatcher(None, a, b, autojunk=False).find_longest_match()
    return found.size >= min(40, 0.8 * min(len(a), len(b)))


def matches(pack: Pack, name: str) -> dict[str, list[dict[str, Any]]]:
    """For each of our records, the sorted clauses that cover it."""
    found = intake.clauses(pack)
    return {
        record: [
            c
            for c in found
            if c["paragraph"] == spec["paragraph"]
            and any(overlaps(c["quote"], t) for t in spec["texts"])
        ]
        for record, spec in records(name).items()
    }


def selected(pack: Pack, name: str) -> list[str]:
    """The checkable clauses that cover one of our records."""
    ids = {
        c["id"]
        for cs in matches(pack, name).values()
        for c in cs
        if c["verdict"] == "checkable"
    }
    return sorted(ids)


# ----------------------------------------------------------------- adapters

ADAPT = """# Translate between two sets of names

Two teams described the same rules with different inputs and outputs.
`ours.json` and `theirs.json` hold, per rule, the names, kinds and meanings,
and the text the rule comes from. Write `adapters.py`, which turns a case in
our names into the same case in theirs:

    from datetime import timedelta
    from decimal import Decimal

    ADAPTERS = {
        "our-rule-id": [
            {
                "rule": "their-rule-id",
                "x": lambda x: {"their_input": x["our_input"], ...},
                "y": lambda x, y: {"their_output": y["our_output"], ...},
            },
        ],
    }

- One list per rule in `ours.json`, naming every one of their rules that
  decides the same thing. An empty list if none does.
- `x` takes our inputs and returns all of theirs. `y` takes our inputs and
  outputs and returns their outputs, or only those that ours determine.
- Say the same case, no more. Where they ask for something ours does not
  give, use the value that makes the case the ordinary one our rule is about,
  and say so in a comment. If they have dates where we have a count of days,
  start at 2026-01-05 and build dates that give that count. Return None from
  `x` if a case cannot be said in their names.
- Do not judge what the rules require. You are not told, and it does not
  matter here.

Values: ints are `int`; amounts and percentages `Decimal`; dates
`datetime.date`; bools `bool`; enums the strings listed. `adapters.py` may
import only calendar, datetime, decimal, itertools and math. Work only from
this folder. When it is written, read it back once for errors, then stop.
"""


def _spec(pack: Pack, rule_id: str, texts: list[str]) -> dict[str, Any]:
    spec = blind.interface(rule_id, pack)
    return {"inputs": spec["inputs"], "outputs": spec["outputs"], "text": texts}


def our_rules(pack: Pack, name: str) -> list[str]:
    """Our rules whose clause made it into one of their rules."""
    used = {c for entry in pack.interface.values() for c in entry["clauses"]}
    known = records(name)
    return [
        known[record]["rule"]
        for record, found in matches(pack, name).items()
        if known[record]["rule"] and used & {c["id"] for c in found}
    ]


def _known_inputs(rule: Rule) -> list[dict[str, Any]]:
    return [x for x in rule.probes() if rule.valid(x)]


def check_adapters(pack: Pack, wanted: list[str], folder: Path) -> list[str]:
    """Whether every adapter gives their kinds on our probes."""
    path = folder / "adapters.py"
    if not path.exists():
        return ["adapters.py is missing"]
    try:
        found = packs.run_file(path, {}).ADAPTERS
    except Exception as exc:  # noqa: BLE001
        return [f"adapters.py: {type(exc).__name__}: {exc}"]
    problems = [f"no entry for {r}" for r in wanted if r not in found]
    for rule_id in set(wanted) & set(found):
        rule = ours().rule(rule_id)
        spec = blind.interface(rule_id, ours())
        ys = {
            k: blind._candidates(v["kind"], v.get("values", []), ["1"], {})[0]
            if v["kind"] != "date"
            else next(iter([*_dates(rule)]))
            for k, v in spec["outputs"].items()
        }
        for adapter in found[rule_id]:
            try:
                theirs = pack.interface[adapter["rule"]]
                for x in _known_inputs(rule):
                    given = adapter["x"](dict(x))
                    if given is None:
                        continue
                    problems += _misfit(rule_id, given, theirs["inputs"], True)
                    said = adapter["y"](dict(x), dict(ys))
                    problems += _misfit(rule_id, said, theirs["outputs"], False)
            except Exception as exc:  # noqa: BLE001
                problems.append(f"{rule_id}: {type(exc).__name__}: {exc}")
    return sorted(set(problems))


def _dates(rule: Rule) -> list[Any]:
    import datetime as dt

    days = [
        v for x in _known_inputs(rule) for v in x.values() if isinstance(v, dt.date)
    ]
    return days or [dt.date(2026, 1, 5)]


def _misfit(
    rule_id: str, given: dict[str, Any], spec: dict[str, Any], every: bool
) -> list[str]:
    if set(given) - set(spec) or (every and set(given) != set(spec)):
        return [f"{rule_id}: names {sorted(given)}, theirs are {sorted(spec)}"]
    return [
        f"{rule_id}: {k} is not {spec[k]['kind']}"
        for k, v in given.items()
        if not intake.kinds_fit(v, spec[k])
    ]


def adapt(
    pack: Pack,
    name: str,
    send: bool,
    work_dir: Path | None = None,
    run: Callable[[Path], intake.Session] = intake.run_session,
) -> tuple[Path, float]:
    wanted = our_rules(pack, name)
    known = {r["rule"]: r["texts"] for r in records(name).values()}
    found = {c["id"]: c for c in intake.clauses(pack)}
    folder = intake._desk(work_dir, "adapt")
    packs._write(folder / "ours.json", {r: _spec(ours(), r, known[r]) for r in wanted})
    packs._write(
        folder / "theirs.json",
        {
            r: _spec(pack, r, [found[c]["quote"] for c in entry["clauses"]])
            for r, entry in pack.interface.items()
        },
    )
    (folder / "TASK.md").write_text(ADAPT, encoding="utf-8")
    if not send:
        return folder, 0.0
    cost = intake.work([folder], lambda f: check_adapters(pack, wanted, f), run)
    intake._keep(pack, "adapt", folder)
    text = (folder / "adapters.py").read_text(encoding="utf-8")
    (pack.folder / "adapters.py").write_text(text, encoding="utf-8", newline="\n")
    return folder, cost


# ------------------------------------------------------------------ scoring


def _verdict(
    parts: list[tuple[Rule, dict[str, Any], dict[str, Any]]],
) -> bool:
    """Whether the outputs are a proven break of any of the rules."""
    return any(
        rule.valid(x) and rule.breaks_every_reading(x, y) for rule, x, y in parts
    )


def points(rule: Rule, theirs: str) -> list[dict[str, Any]]:
    """Our probes, then our sweep over the numbers in their rules too."""
    lines = "\n".join(f"       {n}" for n in re.findall(r"\d+(?:\.\d+)?", theirs))
    return sweep.inputs(rule, lines, budget=POINTS)


def score_rule(pack: Pack, rule_id: str, adapters: list[dict[str, Any]]) -> dict:
    """Ours against each of their encodings and the two merged."""
    rule, spec = ours().rule(rule_id), blind.interface(rule_id, ours())
    named = [a["rule"] for a in adapters]
    text = "\n".join(
        p.read_text(encoding="utf-8") for r in named for p in pack.rule_files(r)
    )
    sides = {
        side: {r: packs.encoding(pack, r, side) for r in named} for side in packs.SIDES
    }
    out: dict[str, Any] = {
        "rule": rule_id,
        "theirs": named,
        "points": 0,
        "not expressible": 0,
        "flagged": any(intake.disagreements(pack, r) for r in named),
        "differs": {side: 0 for side in packs.SIDES},
        "stricter than every reading of ours": 0,
        "examples": {},
    }

    def example(kind: str, x: dict, y: dict) -> None:
        out["examples"].setdefault(kind, f"{blind._show(x)} -> {blind._show(y)}")

    for x in points(rule, text):
        given = [(a, a["x"](dict(x))) for a in adapters]
        given = [(a, g) for a, g in given if g is not None]
        if not given:
            out["not expressible"] += 1
            continue
        out["points"] += 1
        texts = {o: blind._texts(rule, x, o) for o in spec["outputs"]}
        for a, g in given:
            for side in sides.values():
                for o in side[a["rule"]].outputs:
                    more = blind._texts(side[a["rule"]], g, o)
                    for mine in texts.values():
                        mine += more
        choices = [
            blind._candidates(v["kind"], v.get("values", []), texts[o], x)
            for o, v in spec["outputs"].items()
        ]
        for combo in itertools.product(*choices):
            y = dict(zip(spec["outputs"], combo, strict=True))
            said = [(a["rule"], g, a["y"](dict(x), dict(y))) for a, g in given]
            every, some = blind._verdict(rule, x, y)
            verdicts = {
                side: _verdict([(rules[r], g, o) for r, g, o in said])
                for side, rules in sides.items()
            }
            for side, verdict in verdicts.items():
                if verdict != every:
                    out["differs"][side] += 1
                    example(f"{side} {'stricter' if verdict else 'looser'}", x, y)
            both = any(
                _verdict([(rules[r], g, o) for rules in [sides["a"]]])
                and _verdict([(rules[r], g, o) for rules in [sides["b"]]])
                for r, g, o in said
            )
            if both and not some:
                out["stricter than every reading of ours"] += 1
                example("merged stricter", x, y)
    return out


def _row(name: str, rule_id: str) -> dict[str, Any]:
    pack = packs.load(OUT / name)
    adapters = packs.run_file(pack.folder / "adapters.py", {}).ADAPTERS[rule_id]
    if not adapters:
        return {"rule": rule_id, "theirs": [], "points": 0}
    return score_rule(pack, rule_id, adapters)


def score() -> dict[str, Any]:
    """The four bars over both sets, a rule to a process."""
    found, jobs = {}, []
    for name in SETS:
        pack = packs.load(OUT / name)
        for record, cs in matches(pack, name).items():
            found[record] = sorted({c["verdict"] for c in cs})
        jobs += [(name, rule_id) for rule_id in our_rules(pack, name)]
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(_row, *zip(*jobs, strict=True)))
    sides = [(r, side) for r in rows for side in packs.SIDES]
    right = [bool(r["points"]) and r["differs"][side] == 0 for r, side in sides]
    wrong = [r for r in rows if not r["points"] or any(r["differs"].values())]
    flagged = [r for r in wrong if r.get("flagged")]
    stricter = [r["rule"] for r in rows if r.get("stricter than every reading of ours")]
    n = sum("checkable" in v for v in found.values())
    return {
        "clauses found": {"n": n, "of": len(found), "pass": n >= 24},
        "encodings right": {
            "n": sum(right),
            "of": len(right),
            "pass": sum(right) >= 0.8 * len(right),
        },
        "wrong rules flagged": {
            "n": len(flagged),
            "of": len(wrong),
            "pass": len(flagged) >= 0.8 * len(wrong),
        },
        "stricter than ours": {"rules": stricter, "pass": not stricter},
        "clauses": found,
        "rules": rows,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cobol_archaeologist.intake_eval")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("select").add_argument("set", choices=SETS)
    p = sub.add_parser("adapt")
    p.add_argument("set", choices=SETS)
    p.add_argument("--send", action="store_true")
    p.add_argument("--work", type=Path)
    sub.add_parser("score")
    args = parser.parse_args(argv)
    if args.command == "score":
        result = score()
        packs._write(OUT / "score.json", result)
        print(json.dumps({k: v for k, v in result.items() if k != "rules"}, indent=1))
        return 0
    pack = packs.load(OUT / args.set)
    if args.command == "select":
        print(" ".join(selected(pack, args.set)))
        return 0
    folder, cost = adapt(pack, args.set, args.send, args.work)
    print(f"{folder}: ${cost:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
