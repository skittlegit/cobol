"""Bindings: how a rule's inputs and outputs meet a program's ACCEPTs and DISPLAYs.

A binding is a JSON file. ``accept`` lists every line the program reads, in
order: each either carries a rule input (``input``, with an optional value
``map`` or date ``format``, or ``minus``: other rule inputs subtracted from
it, for a program that reads a difference such as working days) or a fixed
``value``. ``display`` maps each rule
output to the ``label`` the program prints before it and the ``field`` it
prints, with an optional ``map`` from printed text to the rule's value or a
date ``format``.
``assume`` fixes rule inputs the program does not see, each with a reason.
``rejects`` lists the start of any line the program prints when it refuses
an input (its own validation); such runs are not judged. ``paragraph`` names
the paragraph that decides the outputs; a failing run must reach it.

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

from cobol_archaeologist.layout import Item, decode, encode, fields
from cobol_archaeologist.rules import Rule, Var


@dataclass
class Binding:
    program: Path
    rule: str
    accept: list[dict[str, Any]]
    display: dict[str, dict[str, Any]]
    effective: str | None = None
    assume: dict[str, Any] = field(default_factory=dict)
    notes: str = ""
    rejects: list[str] = field(default_factory=list)
    paragraph: str | None = None

    @classmethod
    def load(cls, path: Path, root: Path | None = None) -> Binding:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        root = root or Path(path).resolve().parents[3]
        return cls(
            program=root / data["program"],
            rule=data["rule"],
            accept=data["accept"],
            display=data["display"],
            effective=data.get("effective"),
            assume={k: v["value"] for k, v in data.get("assume", {}).items()},
            notes=data.get("notes", ""),
            rejects=data.get("rejects", []),
            paragraph=data.get("paragraph"),
        )

    def bound_inputs(self) -> set[str]:
        """The rule inputs the program reads (assumed ones are fixed, not read)."""
        return {
            name
            for line in self.accept
            if "input" in line
            for name in [line["input"], *line.get("minus", [])]
        }

    def assumed(self, rule: Rule) -> dict[str, Any]:
        """The assumed inputs as values of the rule's input kinds."""
        kinds = {var.name: var for var in rule.inputs}
        return {k: value_from_json(kinds[k], v) for k, v in self.assume.items()}


class Interface:
    """A binding resolved against one program's source."""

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
        out = []
        for line in self.binding.accept:
            item = self.items[line["field"].upper()]
            if "value" in line:
                out.append(encode(item, line["value"]))
                continue
            value = x[line["input"]]
            if "minus" in line:
                value = value - sum(x[name] for name in line["minus"])
            if "format" in line:
                value = value.strftime(line["format"])
            elif "map" in line:
                key = str(value).lower() if isinstance(value, bool) else str(value)
                if key not in line["map"]:
                    raise ValueError(f"no program code for {line['input']}={value}")
                value = line["map"][key]
            out.append(encode(item, value))
        return out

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
            if "format" in spec:
                try:
                    value = dt.datetime.strptime(str(value), spec["format"]).date()
                except ValueError:
                    value = f"unparsed:{value}"
            elif "map" in spec:
                value = spec["map"].get(str(value), f"unmapped:{value}")
            result[name] = value
        return result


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
