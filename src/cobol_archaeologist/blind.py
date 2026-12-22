"""A3: a second, blind encoding of the rulebook, and the comparison.

``packet(folder)`` writes what the blind session gets: the verbatim text of
each rule's paragraphs in every pinned document, the dated facts the texts
alone do not give, the template interface (``rulekit.py``, the core of
:mod:`rules` without any rule), and for each rule the names, kinds and
meanings of its inputs and outputs. It gets no thresholds, readings, versions
or provisos: those are what it encodes.

``compare(theirs)`` runs both rulebooks over the boundary inputs of both, on
every date either changes version, and lists where they disagree: on whether
an input is valid, on what breaks every reading (a proven finding) or some
reading (depends on reading), on invariance, and on the source.
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import inspect
import itertools
import json
import math
import random
import re
import sys
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

from cobol_archaeologist import rules
from cobol_archaeologist.packs import Pack
from cobol_archaeologist.packs import load as load_pack
from cobol_archaeologist.rules import Rule


def interface(rule_id: str, pack: Pack | None = None) -> dict[str, Any]:
    """The rule's inputs (kind, values, meaning) and outputs (kind, meaning)."""
    pack = pack or load_pack()
    spec = pack.interface[rule_id]
    if "clauses" in spec:  # drafted by intake: it already holds the kinds
        sides = {k: spec[k] for k in ("inputs", "outputs")}
        return {"record": spec["clauses"][0], **sides}
    current = pack.versions[rule_id][-1]
    inputs = {
        var.name: {
            "kind": var.kind,
            **({"values": list(var.values)} if var.values else {}),
            "meaning": spec["inputs"][var.name],
        }
        for var in current.inputs
    }
    outputs = {}
    for name in current.outputs:
        kind, meaning, *values = spec["outputs"][name]
        outputs[name] = {
            "kind": kind,
            **({"values": list(values[0])} if values else {}),
            "meaning": meaning,
        }
    return {"record": current.record, "inputs": inputs, "outputs": outputs}


def _kit() -> str:
    """The template interface: the core of :mod:`rules`, with no rule in it."""
    parts = [
        '"""The rule template. Each rule is a Rule; see TASK.md."""\n',
        "from __future__ import annotations\n",
        "from collections.abc import Callable",
        "from dataclasses import dataclass, field",
        "from typing import Any\n\n",
    ]
    for obj in (
        rules.Allowed,
        rules.exactly,
        rules.one_of,
        rules.at_least,
        rules.at_most,
    ):
        parts.append(inspect.getsource(obj) + "\n")
    parts.append('ANYTHING = Allowed(lambda value: True, "anything")\n\n')
    parts.append(inspect.getsource(rules.Var) + "\n")
    parts.append("Reading = Callable[[dict[str, Any]], dict[str, Allowed]]\n\n")
    parts.append(inspect.getsource(rules.Rule))
    return "\n".join(parts)


TASK = """# Encode credit card and KYC rules

You are encoding Reserve Bank of India rules as executable Python, so that a
program's outputs can be checked against them. Work only from the files in
this folder. There is no other information to find: no web, no repository.

## The files

- `documents.md`: the documents the texts come from, with their dates, and
  dated facts the texts alone do not give.
- `sources/<rule-id>.md`: for each rule, the verbatim paragraphs from every
  document version that has one. Where a passage holds several items, the
  one to encode is named.
- `interface.json`: for each rule, its inputs (name, kind, meaning) and
  outputs (name, kind, meaning). These are fixed: use exactly these names.
- `rulekit.py`: the template. Import from it; do not change it.

## What to write

`blind_rules.py`, defining `VERSIONS: dict[str, list[Rule]]`, a list of
versions for each rule id in `interface.json`, in date order.
Write `NOTES.md` alongside: for each rule, the readings you chose and why,
anything you left out, and any condition in the text that the interface has
no input for.

For each rule and version:

- `effective`: the ISO date the version took effect. Make a new version only
  where what the rule requires changes; decide dates from `documents.md`.
  A rule with no text before some date has no version before it.
- `readings`: each reasonable reading of the text as a separate reading: a
  function from inputs to `{output: Allowed}`. Where the text is ambiguous
  (how a period is counted, what a phrase covers), encode every reasonable
  reading. An output a reading does not constrain is left out, or given
  `ANYTHING`.
- Rules are one-sided. Constrain only what the text requires or forbids: an
  outcome kinder to the customer than the text demands (a larger penalty,
  consent sought when not needed, an earlier review) is allowed.
- `probes`: inputs at every decision boundary of the version, on both sides
  of each threshold, so two encodings can be compared on them.
- `valid`: inputs that are impossible together are not valid (default: all).
- `invariant_to` and `invariant_outputs`: inputs the text says an output must
  not depend on, and which outputs.
- `source`: "primary", or "secondary" for a version built on a document that
  is not in `sources/`.
- `id` is the rule id, `record` the record in `interface.json`, `cite` your
  citation of the document and paragraph. Other fields are optional.

Values: ints are `int`; amounts and percentages `decimal.Decimal`; dates
`datetime.date`; bools `bool`; enums the strings listed.

When the file is written, read it back once for errors: it will be imported
and run as it stands. Then stop.
"""


def packet(
    folder: Path, only: list[str] | None = None, pack: Pack | None = None
) -> None:
    """Write the blind session's folder, for every rule or ``only`` some."""
    pack = pack or load_pack()
    folder = Path(folder)
    wanted = only or list(pack.versions)
    (folder / "sources").mkdir(parents=True, exist_ok=True)
    lines = ["# Documents", ""]
    for key, doc in pack.about["documents"].items():
        lines += [f"- **{key}**: {doc['about']}"]
    lines += ["", "# Dated facts", ""] + [f"- {f}" for f in pack.about.get("facts", [])]
    (folder / "documents.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for rule_id in wanted:
        excerpts = pack.excerpts[rule_id]
        out = [f"# {rule_id}", ""]
        for ex in excerpts:
            item = f", item {ex['item']}" if ex.get("item") else ""
            out += [f"## {ex['doc']}{item}", "", "```", pack.paragraph(ex), "```", ""]
        (folder / "sources" / f"{rule_id}.md").write_text(
            "\n".join(out), encoding="utf-8"
        )
    spec = {rule_id: interface(rule_id, pack) for rule_id in wanted}
    (folder / "interface.json").write_text(
        json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (folder / "rulekit.py").write_text(_kit(), encoding="utf-8")
    (folder / "TASK.md").write_text(TASK, encoding="utf-8")


# --------------------------------------------------------------- comparison


def load(path: Path) -> dict[str, list[Rule]]:
    """The blind rulebook at ``path``, its versions chained by date and
    rebuilt as :class:`rules.Rule` so both run the same code."""
    folder = Path(path).parent
    sys.path.insert(0, str(folder))
    try:
        spec = importlib.util.spec_from_file_location("blind_rules", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(folder))
        sys.modules.pop("rulekit", None)
    out = {}
    for rule_id, versions in module.VERSIONS.items():
        rebuilt = [
            Rule(
                **{f: getattr(v, f) for f in Rule.__dataclass_fields__ if hasattr(v, f)}
            )
            for v in versions
        ]
        out[rule_id] = rules.chain(rebuilt)
    return out


def _in_force(versions: list[Rule], on: str) -> Rule | None:
    return next((v for v in versions if v.in_force(on)), None)


_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _candidates(kind: str, values: list[str], texts: list[str], x: dict) -> list[Any]:
    """Output values to try: every value either rulebook names for this
    input, its neighbours, and zero."""
    if kind == "bool":
        return [False, True]
    if kind == "enum":
        return list(values)
    if kind == "date":
        days = {dt.date.fromisoformat(d) for t in texts for d in _DATE.findall(t)}
        days |= {v for v in x.values() if isinstance(v, dt.date)}
        return sorted({d + dt.timedelta(days=k) for d in days for k in (-1, 0, 1)})
    step = Decimal(1) if kind == "int" else Decimal("0.01")
    found = {Decimal(n) for t in texts for n in _NUMBER.findall(_DATE.sub("", t))}
    found |= {
        Decimal(v)
        for v in x.values()
        if isinstance(v, (int, Decimal)) and not isinstance(v, bool)
    }
    found.add(Decimal(0))
    out = sorted({n + k * step for n in found for k in (-1, 0, 1)})
    return [n for n in out if n >= 0] + ([n for n in out if n < 0][-1:])


def _texts(rule: Rule, x: dict, out: str) -> list[str]:
    texts = []
    for reading in rule.readings.values():
        try:
            allowed = reading(x).get(out)
        except Exception as exc:  # noqa: BLE001
            texts.append(f"error {exc}")
            continue
        if allowed is not None:
            texts.append(allowed.text)
    return texts


@dataclass
class Disagreement:
    rule: str
    on: str
    kind: str  # version, valid, every, some, invariance, source, error
    detail: str
    examples: list[str] = field(default_factory=list)

    def to_json(self) -> dict[str, Any]:
        return {
            "rule": self.rule,
            "on": self.on,
            "kind": self.kind,
            "detail": self.detail,
            "examples": self.examples[:5],
            "count": len(self.examples),
        }


def _show(x: dict) -> str:
    return ", ".join(f"{k}={v}" for k, v in x.items())


def _invariance(rule: Rule) -> tuple[list[str], list[str]]:
    """The inputs some output must not depend on, and those outputs."""
    if not rule.invariant_to:
        return [], []
    return sorted(rule.invariant_to), sorted(rule.invariant_outputs or rule.outputs)


def _verdict(rule: Rule, x: dict, y: dict) -> tuple[bool, bool]:
    broken = rule.broken(x, y)
    return len(broken) == len(rule.readings), bool(broken)


OUTCOMES = 1000  # tried per input; a rule with several amounts has far more


def outcomes(choices: list[list[Any]]) -> list[tuple[Any, ...]]:
    """Every combination of the outputs' values, or a fixed sample of them."""
    n = math.prod(len(c) for c in choices)
    if n <= OUTCOMES:
        return list(itertools.product(*choices))
    out = []
    for i in random.Random(0).sample(range(n), OUTCOMES):
        combo = []
        for c in choices:
            i, k = divmod(i, len(c))
            combo.append(c[k])
        out.append(tuple(combo))
    return out


def compare_rule(
    rule_id: str, ours: list[Rule], theirs: list[Rule], pack: Pack | None = None
) -> list[Disagreement]:
    found: dict[tuple[str, str, str], Disagreement] = {}

    def note(on: str, kind: str, detail: str, example: str = "") -> None:
        d = found.setdefault(
            (on, kind, detail), Disagreement(rule_id, on, kind, detail)
        )
        if example:
            d.examples.append(example)

    pack = pack or load_pack()
    spec = interface(rule_id, pack)
    dates = sorted({v.effective for v in ours + theirs} | {pack.anchor})
    for on in dates:
        a, b = _in_force(ours, on), _in_force(theirs, on)
        if (a is None) != (b is None):
            note(
                on,
                "version",
                f"ours {'none' if a is None else a.effective}, "
                f"theirs {'none' if b is None else b.effective}",
            )
            continue
        if a is None:
            continue
        if a.source != b.source:
            note(on, "source", f"ours {a.source}, theirs {b.source}")
        if _invariance(a) != _invariance(b):
            note(on, "invariance", f"ours {_invariance(a)}, theirs {_invariance(b)}")
        probes = []
        for rule_ in (a, b):
            try:
                probes += rule_.probes()
            except Exception as exc:  # noqa: BLE001
                note(
                    on,
                    "error",
                    f"probes of {'ours' if rule_ is a else 'theirs'}: {exc}",
                )
        seen = set()
        for x in probes:
            key = tuple(sorted((k, str(v)) for k, v in x.items()))
            if key in seen:
                continue
            seen.add(key)
            try:
                va, vb = bool(a.valid(x)), bool(b.valid(x))
            except Exception as exc:  # noqa: BLE001
                note(on, "error", f"valid: {type(exc).__name__}", _show(x))
                continue
            if va != vb:
                note(on, "valid", f"ours {va}, theirs {vb}", _show(x))
            if not (va and vb):
                continue
            outs = list(spec["outputs"])
            choices = [
                _candidates(
                    spec["outputs"][o]["kind"],
                    spec["outputs"][o].get("values", []),
                    _texts(a, x, o) + _texts(b, x, o),
                    x,
                )
                for o in outs
            ]
            for combo in outcomes(choices):
                y = dict(zip(outs, combo, strict=True))
                try:
                    ea, sa = _verdict(a, x, y)
                    eb, sb = _verdict(b, x, y)
                except Exception as exc:  # noqa: BLE001
                    note(on, "error", f"reading: {type(exc).__name__}: {exc}", _show(x))
                    break
                if ea != eb:
                    note(
                        on,
                        "every",
                        f"breaks every reading: ours {ea}, theirs {eb}",
                        f"{_show(x)} -> {_show(y)}",
                    )
                elif sa != sb:
                    note(
                        on,
                        "some",
                        f"breaks some reading: ours {sa}, theirs {sb}",
                        f"{_show(x)} -> {_show(y)}",
                    )
    return list(found.values())


def compare(
    theirs: dict[str, list[Rule]], pack: Pack | None = None
) -> list[Disagreement]:
    pack = pack or load_pack()
    out = []
    for rule_id, ours in pack.versions.items():
        if rule_id not in theirs:
            out.append(Disagreement(rule_id, "", "version", "theirs has no such rule"))
            continue
        out += compare_rule(rule_id, ours, theirs[rule_id], pack)
    return out


def main(argv: list[str]) -> int:
    if argv[:1] == ["packet"]:
        packet(Path(argv[1]), argv[2:] or None)
        return 0
    if argv[:1] == ["compare"]:
        # Later rulebooks replace earlier ones rule by rule (a re-run session).
        theirs: dict[str, list[Rule]] = {}
        for path in argv[1:]:
            theirs |= load(Path(path))
        found = compare(theirs)
        print(json.dumps([d.to_json() for d in found], indent=2, default=str))
        return 0
    print(
        "usage: blind packet <folder> [<rule-id> ...]"
        " | blind compare <blind_rules.py> [<re-run blind_rules.py> ...]"
    )
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
