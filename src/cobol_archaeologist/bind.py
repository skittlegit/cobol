"""Bindings: how a rule's inputs and outputs meet a program's ACCEPTs and DISPLAYs.

A binding is a JSON file. ``accept`` lists every line the program reads, in
order: each either carries a rule input (``input``, with an optional value
``map`` or date ``format``; or ``plus`` and ``minus``, other rule inputs
added to it or subtracted from it, and ``add``, a whole number added, for a
program that reads a sum or a difference such as working days or days
between two dates; ``max``, other rule inputs of which it reads the
largest; ``times``, a multiplier; ``months_from``, another date input, for a
program that reads whole calendar months between two dates; ``epoch``, an ISO
date, for a program that reads a day number) or a fixed ``value``. ``display`` maps each rule
output to the ``label`` the program prints before it and the ``field`` it
prints, with an optional ``map`` from printed text to the rule's value or a
date ``format``.
``assume`` fixes rule inputs the program does not see, each with a reason:
a ``value``, or ``same_as``, another rule input it always equals.
``rejects`` lists the start of any line the program prints when it refuses
an input (its own validation); such runs are not judged. ``paragraph`` names
the paragraph that decides the outputs; a failing run must reach it.

A program that reads files instead (a corpus batch program) names its
``corpus`` and gives ``records``: per SELECT name, the ``rows`` the file
holds, each a shipped row (``base``, its index in the shipped data) with
``set`` lines like ``accept`` lines that name a record ``field``; with
``keep``, every other shipped row stays too. ``outputs`` maps each rule
output to a ``file`` it is read from (by SELECT name, with a ``layout``
copybook record when the corpus has none for it): ``count``, its records, or
``sum``, a field added over them, with an optional ``map``. ``exits`` lists
the return codes of a normal run (default 0). Every other file holds its
shipped data.

The binding is a claim about the program. ``prove`` reports it with every
finding, and A4 adds sanity runs that reject bindings the program contradicts.
"""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

from cobol_archaeologist import cobc, files
from cobol_archaeologist.corpus import Corpus
from cobol_archaeologist.layout import (
    Item,
    decode,
    encode,
    fields,
    load,
    offsets,
    store,
)
from cobol_archaeologist.rules import Rule, Var


@dataclass
class Binding:
    program: Path
    rule: str
    pack: str = "rbi"  # the pack the rule is in: its id or folder
    accept: list[dict[str, Any]] = field(default_factory=list)
    display: dict[str, dict[str, Any]] = field(default_factory=dict)
    effective: str | None = None
    assume: dict[str, Any] = field(default_factory=dict)
    same: dict[str, str] = field(default_factory=dict)
    notes: str = ""
    rejects: list[str] = field(default_factory=list)
    paragraph: str | None = None
    corpus: str | None = None
    records: dict[str, dict[str, Any]] = field(default_factory=dict)
    outputs: dict[str, dict[str, Any]] = field(default_factory=dict)
    exits: list[int] = field(default_factory=lambda: [0])

    @classmethod
    def load(cls, path: Path, root: Path | None = None) -> Binding:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        root = root or Path(path).resolve().parents[2]  # data/bindings/X.json
        return cls(
            program=root / data["program"],
            rule=data["rule"],
            pack=data.get("pack", "rbi"),
            accept=data.get("accept", []),
            display=data.get("display", {}),
            effective=data.get("effective"),
            assume={
                k: v["value"] for k, v in data.get("assume", {}).items() if "value" in v
            },
            same={
                k: v["same_as"]
                for k, v in data.get("assume", {}).items()
                if "same_as" in v
            },
            notes=data.get("notes", ""),
            rejects=data.get("rejects", []),
            paragraph=data.get("paragraph"),
            corpus=data.get("corpus"),
            records=data.get("records", {}),
            outputs=data.get("outputs", {}),
            exits=data.get("exits", [0]),
        )

    def lines_in(self) -> list[dict[str, Any]]:
        """Every line that puts a value into the program: ACCEPT lines and
        the ``set`` lines of its records."""
        return [
            *self.accept,
            *(
                line
                for spec in self.records.values()
                for row in spec["rows"]
                for line in row.get("set", [])
            ),
        ]

    def bound_inputs(self) -> set[str]:
        """The rule inputs the program reads (assumed ones are fixed, not read)."""
        return {
            name
            for line in self.lines_in()
            if "input" in line
            for name in [
                line["input"],
                *line.get("plus", []),
                *line.get("minus", []),
                *line.get("max", []),
                *([line["months_from"]] if "months_from" in line else []),
            ]
        }

    def assumed(self, rule: Rule) -> dict[str, Any]:
        """The assumed inputs as values of the rule's input kinds."""
        kinds = {var.name: var for var in rule.inputs}
        return {k: value_from_json(kinds[k], v) for k, v in self.assume.items()}

    def complete(self, rule: Rule, x: dict[str, Any]) -> dict[str, Any]:
        """``x`` with the assumed inputs filled in."""
        full = {**x, **self.assumed(rule)}
        full.update({k: full[source] for k, source in self.same.items()})
        return full


def resolve(line: dict[str, Any], x: dict[str, Any]) -> Any:
    """The value a binding line puts into the program for rule inputs ``x``
    (before it is encoded). ValueError if the program has no code for it."""
    if "value" in line:
        return line["value"]
    value = x[line["input"]]
    for name in line.get("plus", []):
        value = value + x[name]
    for name in line.get("minus", []):
        value = value - x[name]
    if "max" in line:
        value = max([value, *(x[name] for name in line["max"])])
    if "months_from" in line:  # whole calendar months since that date
        start = x[line["months_from"]]
        value = (
            (value.year - start.year) * 12
            + value.month
            - start.month
            - (value.day < start.day)
        )
    if isinstance(value, dt.timedelta):  # a difference of two dates
        value = value.days
    if "add" in line:
        value = value + (
            Decimal(str(line["add"])) if isinstance(value, Decimal) else line["add"]
        )
    if "times" in line:
        value = value * line["times"]
    if "epoch" in line:  # a day number: days since the epoch date
        value = (value - dt.date.fromisoformat(line["epoch"])).days
    if "format" in line:
        value = value.strftime(line["format"])
    elif "map" in line:
        key = str(value).lower() if isinstance(value, bool) else str(value)
        if key not in line["map"]:
            raise ValueError(f"no program code for {line['input']}={value}")
        value = line["map"][key]
    return value


def _mapped(spec: dict[str, Any], value: Any) -> Any:
    if "format" in spec:
        try:
            return dt.datetime.strptime(str(value), spec["format"]).date()
        except ValueError:
            return f"unparsed:{value}"
    if "map" in spec:
        return spec["map"].get(str(value), f"unmapped:{value}")
    return value


@dataclass
class Seen:
    """One run of a program on a binding's lines, as the rule sees it."""

    run: cobc.Run
    outputs: dict[str, Any]
    abended: bool
    rejected: bool


class Interface:
    """A binding resolved against one program's source: ACCEPT and DISPLAY."""

    def __init__(self, binding: Binding, source: str, copybooks: list[Path]):
        self.binding = binding
        self.items: dict[str, Item] = fields(source, copybooks)
        for name in [line["field"] for line in binding.accept] + [
            out["field"] for out in binding.display.values()
        ]:
            if name.upper() not in self.items:
                raise ValueError(f"{binding.program.name} has no item {name}")

    def lines(self, x: dict[str, Any]) -> list[str]:
        """The ACCEPT lines for rule inputs ``x``; ValueError if the program
        cannot represent them."""
        return [
            encode(self.items[line["field"].upper()], resolve(line, x))
            for line in self.binding.accept
        ]

    def compile(
        self,
        program: Path,
        include: list[Path],
        modules: list[Path],
        flags: tuple[str, ...] = cobc.FLAGS,
        trace: bool = False,
    ) -> cobc.Build:
        return cobc.compile_program(
            program, include=include, flags=flags, trace=trace, modules=modules
        )

    def execute(
        self, build: cobc.Build, lines: list[str], clock: str = cobc.DEFAULT_CLOCK
    ) -> Seen:
        """Run ``build`` on ``lines`` (from :meth:`lines`)."""
        run = cobc.run(build, lines=lines, clock=clock)
        return Seen(
            run,
            self.outputs(run.stdout),
            run.timed_out or run.exit_code not in self.binding.exits,
            self.rejected(run.stdout),
        )

    def rejected(self, stdout: str) -> bool:
        """Whether the program refused the input (a ``rejects`` line)."""
        return any(
            line.startswith(prefix)
            for line in stdout.splitlines()
            for prefix in self.binding.rejects
        )

    def outputs(self, stdout: str) -> dict[str, Any]:
        """Rule outputs read from the last line printed under each label."""
        result: dict[str, Any] = {}
        printed = stdout.splitlines()
        for name, spec in self.binding.display.items():
            label = spec["label"]
            hits = [line[len(label) :] for line in printed if line.startswith(label)]
            if not hits:
                continue
            value = decode(self.items[spec["field"].upper()], hits[-1])
            result[name] = _mapped(spec, value)
        return result


_PREPARED: dict[tuple[Any, ...], dict[str, bytes]] = {}  # a file by its rows


class RecordInterface(Interface):
    """A binding resolved against a corpus batch program's files.

    :meth:`lines` gives the records each bound file holds, one line per
    record as ``SELECT:record``: they say exactly what the run reads, so two
    inputs with the same lines are the same run."""

    def __init__(self, binding: Binding):
        self.binding = binding
        self.corpus = Corpus(binding.corpus or "")
        self.name = binding.program.stem.upper()
        self.defs = self.corpus.definitions(self.name)
        self.shipped = self.corpus.shipped(self.defs)
        self.layouts: dict[str, Item] = {}
        for select in [
            *binding.records,
            *(o["file"] for o in binding.outputs.values()),
        ]:
            if select not in self.defs:
                raise ValueError(f"{self.name} has no file {select}")
            spec = next(
                (o for o in binding.outputs.values() if o["file"] == select), {}
            )
            if "layout" in spec:
                self.layouts[select] = self.corpus.record(
                    spec["layout"]["copybook"], spec["layout"]["record"]
                )
            else:
                self.layouts[select] = self.corpus.layout(self.defs[select].assign)
        self.offsets = {s: offsets(r) for s, r in self.layouts.items()}
        self.fields = {
            s: {item.name: item for item in _walk(r)} for s, r in self.layouts.items()
        }
        self.items = {}
        for select, spec in binding.records.items():
            for row in spec["rows"]:
                for line in row.get("set", []):
                    if line["field"].upper() not in self.offsets[select]:
                        raise ValueError(f"{select} has no field {line['field']}")

    def lines(self, x: dict[str, Any]) -> list[str]:
        out = []
        for select, spec in self.binding.records.items():
            shipped = self.shipped.get(select, [])
            rows = list(shipped) if spec.get("keep") else []
            for row in spec["rows"]:
                record = bytearray(shipped[row.get("base", 0)])
                for line in row.get("set", []):
                    name = line["field"].upper()
                    at, size = self.offsets[select][name]
                    item = self.fields[select][name]
                    record[at : at + size] = store(item, resolve(line, x))
                if spec.get("keep"):
                    rows[row.get("base", 0)] = bytes(record)
                else:
                    rows.append(bytes(record))
            out += [f"{select}:{r.decode('latin-1')}" for r in rows]
        return out

    def compile(
        self,
        program: Path,
        include: list[Path],
        modules: list[Path],
        flags: tuple[str, ...] = cobc.FLAGS,
        trace: bool = False,
    ) -> cobc.Build:
        return self.corpus.build(self.name, trace, program, flags, include)

    def _inputs(self, lines: list[str]) -> dict[str, bytes]:
        """The run directory's files: each file is built once for the rows
        it holds, so the files no input changes are built once in all."""
        records: dict[str, list[bytes]] = {  # as files.prepare: empty if unshipped
            s: [] for s, d in self.defs.items() if d.organization != "indexed" or d.key
        }
        records.update(self.shipped)
        for select in self.binding.records:
            records[select] = []
        for line in lines:
            select, _, text = line.partition(":")
            records[select].append(text.encode("latin-1"))
        prepared: dict[str, bytes] = {}
        for select, rows in records.items():
            key = (self.name, select, *rows)
            if key not in _PREPARED:
                _PREPARED[key] = files.prepare(
                    {select: self.defs[select]}, {select: rows}
                )
            prepared.update(_PREPARED[key])
        spec = self.corpus.spec["batch"].get(self.name, {})
        for dd, text in spec.get("text", {}).items():
            prepared[dd] = text.encode()
        return prepared

    def execute(
        self, build: cobc.Build, lines: list[str], clock: str = cobc.DEFAULT_CLOCK
    ) -> Seen:
        inputs = self._inputs(lines)
        spec = self.corpus.spec["batch"].get(self.name, {})
        parm = [spec["parm"]] if "parm" in spec else []
        run = cobc.run(build, lines=parm, files=inputs, clock=clock)
        abended = run.timed_out or run.exit_code not in self.binding.exits
        outputs: dict[str, Any] = {}
        if not abended:
            after = {**inputs, **run.files}
            for name, out in self.binding.outputs.items():
                select = out["file"]
                rows = files.read(self.defs[select], after)
                if out.get("count"):
                    value: Any = len(rows)
                else:
                    at, size = self.offsets[select][out["sum"].upper()]
                    item = self.fields[select][out["sum"].upper()]
                    try:
                        value = sum(
                            (load(item, r[at : at + size]) for r in rows), Decimal(0)
                        )
                    except ValueError:  # not a number: a data exception on z/OS
                        return Seen(run, {}, True, self.rejected(run.stdout))
                outputs[name] = _mapped(out, value)
        return Seen(run, outputs, abended, self.rejected(run.stdout))


def _walk(item: Item) -> list[Item]:
    return [item, *(i for c in item.children for i in _walk(c))]


def interface(binding: Binding, source: str, copybooks: list[Path]) -> Interface:
    """The interface a binding describes: files for a corpus program,
    ACCEPT and DISPLAY otherwise."""
    if binding.corpus:
        return RecordInterface(binding)
    return Interface(binding, source, copybooks)


def value_from_json(var: Var, raw: Any) -> Any:
    """A rule input written in JSON (dates as ISO text, amounts as strings)."""
    if var.kind == "date":
        return dt.date.fromisoformat(raw)
    if var.kind in ("amount", "pct"):
        return Decimal(str(raw))
    if var.kind == "int":
        return int(raw)
    if var.kind == "bool" and isinstance(raw, str):
        return raw.lower() in ("true", "y", "yes", "1")
    return raw


def value_to_json(value: Any) -> Any:
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    return value


def inputs_from_json(rule: Rule, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    kinds = {var.name: var for var in rule.inputs}
    return [{k: value_from_json(kinds[k], v) for k, v in row.items()} for row in rows]
