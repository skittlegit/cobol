"""Data items of a program, and the text its runs read and write.

``encode`` turns a value into the line an ``ACCEPT`` reads, and refuses any
value GnuCOBOL would mangle: ACCEPT reads only as many characters as the item
holds, so the text must fit. ``decode`` reads what ``DISPLAY`` writes under
``-std=ibm``: digits with an implied decimal point and, for signed items, a
trailing sign.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

from cobol_archaeologist.cleaner import preprocess
from cobol_archaeologist.copybooks import expand


@dataclass(frozen=True)
class Pic:
    kind: str  # "9" numeric, "X" alphanumeric
    digits: int  # numeric digits, or characters for "X"
    scale: int  # digits after the implied decimal point
    signed: bool


@dataclass
class Item:
    level: int
    name: str
    line: int  # in ``file``: the program itself when "", else a copybook
    file: str = ""
    pic: Pic | None = None
    usage: str = "DISPLAY"
    value: str | None = None
    occurs: int = 1
    children: list[Item] = field(default_factory=list)
    conditions: dict[str, tuple[str, ...]] = field(default_factory=dict)
    redefines: str | None = None

    @property
    def size(self) -> int:
        """Characters one occurrence holds in display form."""
        if self.pic is not None:
            return self.pic.digits
        return sum(c.size * c.occurs for c in self.children if c.redefines is None)

    @property
    def storage(self) -> int:
        """Bytes one occurrence takes in a record."""
        if self.pic is not None:
            digits = self.pic.digits
            if self.usage in ("COMP-3", "PACKED-DECIMAL"):
                return digits // 2 + 1
            if self.usage in ("COMP", "COMP-5", "BINARY"):
                return 2 if digits <= 4 else 4 if digits <= 9 else 8
            return digits
        return sum(c.storage * c.occurs for c in self.children if c.redefines is None)


def offsets(record: Item) -> dict[str, tuple[int, int]]:
    """Byte offset and length of every named item in ``record`` (the first
    occurrence of anything under an OCCURS)."""
    found: dict[str, tuple[int, int]] = {}

    def walk(item: Item, at: int) -> None:
        if item.name != "FILLER":
            found.setdefault(item.name, (at, item.storage * item.occurs))
        here = at
        starts: dict[str, int] = {}
        for child in item.children:
            start = starts.get(child.redefines, here) if child.redefines else here
            starts[child.name] = start
            walk(child, start)
            if child.redefines is None:
                here = start + child.storage * child.occurs

    walk(record, 0)
    return found


_REPEAT = re.compile(r"([9XAVSPZB0/,.*$+-])\((\d+)\)")
_EDIT = set("9ZB0/,.*$+-")


def parse_pic(text: str) -> Pic:
    """A PICTURE string. Numeric edited ones (``-ZZZ,ZZ9.99``) are kind "E":
    ``digits`` is then the characters printed and ``scale`` the digits after
    the point."""
    expanded = _REPEAT.sub(lambda m: m[1] * int(m[2]), text.upper().replace(" ", ""))
    signed = expanded.startswith("S")
    body = expanded.lstrip("S")
    if set(body) <= {"X", "A"}:
        return Pic("X", len(body), 0, False)
    edited = body[:-2] if body.endswith(("CR", "DB")) else body
    if set(edited) <= _EDIT and set(edited) - {"9"} and edited.count(".") <= 1:
        _, _, fraction = edited.partition(".")
        sign = edited != body or bool(set(edited) & {"+", "-"})
        return Pic("E", len(body), sum(c in "9Z*" for c in fraction), sign)
    if not set(body) <= {"9", "V"} or body.count("V") > 1:
        raise ValueError(f"unsupported PICTURE {text!r}")
    whole, _, fraction = body.partition("V")
    return Pic("9", len(whole) + len(fraction), len(fraction), signed)


_ENTRY = re.compile(r"^\s*(\d{1,2})\s+([A-Z0-9-]+)(.*)$", re.IGNORECASE)
_PIC = re.compile(r"\bPIC(?:TURE)?\s+(?:IS\s+)?(\S+?)(?=\.?(?:\s|$))", re.IGNORECASE)
_USAGE = re.compile(r"\b(COMP-3|COMP-5|COMP|BINARY|PACKED-DECIMAL)\b", re.IGNORECASE)
_OCCURS = re.compile(r"\bOCCURS\s+(\d+)", re.IGNORECASE)
_REDEFINES = re.compile(r"\bREDEFINES\s+([A-Z0-9-]+)", re.IGNORECASE)
_VALUE = re.compile(r"\bVALUES?\s+(?:IS\s+|ARE\s+)?(.+?)\.?\s*$", re.IGNORECASE)
_LITERAL = re.compile(r"'[^']*'|\"[^\"]*\"|[+-]?\d*\.?\d+|[A-Z-]+", re.IGNORECASE)


def _entries(source: str) -> list[tuple[int, str]]:
    """Data division entries joined across continuation lines, each with the
    original line it starts on."""
    text = preprocess(source).text
    lines = text.splitlines()
    start = next(
        (i for i, line in enumerate(lines) if "DATA DIVISION" in line.upper()), None
    )
    end = next(
        (i for i, line in enumerate(lines) if "PROCEDURE DIVISION" in line.upper()),
        len(lines),
    )
    if start is None:
        return []
    entries: list[tuple[int, str]] = []
    for number in range(start + 1, end):
        raw = lines[number]
        if len(raw) > 6 and raw[6] in "*/":
            continue
        code = raw[7:72] if len(raw) > 7 else ""
        if not code.strip():
            continue
        if _ENTRY.match(code) and code.split()[0].isdigit():
            entries.append((number + 1, code.strip()))
        elif entries and not code.strip().upper().endswith("SECTION."):
            line, previous = entries[-1]
            entries[-1] = (line, previous + " " + code.strip())
    return entries


def fields(source: str, copybooks: list[Path] | None = None) -> dict[str, Item]:
    """Every named data item, by name (FILLER items are skipped). COPY
    statements are expanded from ``copybooks``; each item keeps the file and
    line it is written on."""
    line_map = []
    if copybooks:
        expansion = expand(source, copybooks)
        source, line_map = expansion.text, expansion.line_map
    items: dict[str, Item] = {}
    stack: list[Item] = []
    for expanded_line, entry in _entries(source):
        file, line = _origin(expanded_line, line_map)
        match = _ENTRY.match(entry)
        level, name, rest = int(match[1]), match[2].upper(), match[3]
        if level == 88:
            values = tuple(
                lit.strip("'\"")
                for lit in _LITERAL.findall(_VALUE.search(rest)[1])
                if lit.upper() not in ("THRU", "THROUGH")
            )
            if stack:
                stack[-1].conditions[name] = values
            continue
        item = Item(level=level, name=name, line=line, file=file)
        if pic := _PIC.search(rest):
            item.pic = parse_pic(pic[1])
        if usage := _USAGE.search(rest):
            item.usage = usage[1].upper()
        if occurs := _OCCURS.search(rest):
            item.occurs = int(occurs[1])
        if redefines := _REDEFINES.search(rest):
            item.redefines = redefines[1].upper()
        if value := _VALUE.search(rest):
            item.value = value[1].strip().strip("'\"")
        while stack and stack[-1].level >= level:
            stack.pop()
        if stack and level != 77:
            stack[-1].children.append(item)
        stack.append(item)
        if name != "FILLER":
            items[name] = item
    return items


def _origin(line: int, line_map: list) -> tuple[str, int]:
    for entry in line_map:
        if entry.expanded_start <= line <= entry.expanded_end:
            return (
                entry.source_file,
                entry.source_line_start + line - entry.expanded_start,
            )
    return "", line


def encode(item: Item, value: object) -> str:
    """The ACCEPT line that puts ``value`` into ``item``."""
    if item.pic is None:
        text = str(value)
        if len(text) != item.size:
            raise ValueError(f"{item.name} needs {item.size} characters, got {text!r}")
        return text
    if item.pic.kind == "E":
        raise ValueError(f"{item.name} is numeric edited: printed, not read")
    if item.pic.kind == "X":
        text = str(value)
        if len(text) > item.size:
            raise ValueError(f"{text!r} does not fit {item.name}")
        return text
    try:
        number = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"{value!r} is not a number for {item.name}") from exc
    pic = item.pic
    if number < 0 and not pic.signed:
        raise ValueError(f"{item.name} is unsigned, got {number}")
    if number != number.quantize(Decimal(1).scaleb(-pic.scale)):
        raise ValueError(f"{item.name} holds {pic.scale} decimals, got {number}")
    if abs(number) >= Decimal(10) ** (pic.digits - pic.scale):
        raise ValueError(f"{number} has too many digits for {item.name}")
    text = format(number.normalize(), "f") if number else "0"
    if len(text) > item.size:
        raise ValueError(f"{text!r} is longer than {item.name} ({item.size})")
    return text


def decode(item: Item, text: str) -> Decimal | str:
    """The value of ``item`` from its DISPLAY text."""
    if item.pic is None or item.pic.kind == "X":
        return text.rstrip()
    if item.pic.kind == "E":
        plain = re.sub(r"[\s,$*/]", "", text.upper())
        negative = plain.endswith(("CR", "DB")) or "-" in plain
        digits = re.sub(r"CR$|DB$|[+-]", "", plain)
        try:
            number = Decimal(digits or "0")
        except InvalidOperation as exc:
            raise ValueError(f"not a number for {item.name}: {text!r}") from exc
        return -number if negative else number
    match = re.fullmatch(r"\s*([+-]?)(\d+)([+-]?)\s*", text)
    if match is None:
        raise ValueError(f"not a number for {item.name}: {text!r}")
    sign = match[1] or match[3]
    number = Decimal(int(match[2])).scaleb(-item.pic.scale)
    return -number if sign == "-" else number


def store(item: Item, value: object) -> bytes:
    """``value`` as ``item`` holds it in a record: DISPLAY numbers as digits
    with GnuCOBOL's trailing sign (the last digit 0-9 as p-y when negative),
    text padded with spaces. ValueError if it does not fit."""
    if item.pic is None or item.pic.kind == "X":
        text = str(value).encode()
        if len(text) > item.storage:
            raise ValueError(f"{value!r} does not fit {item.name}")
        return text.ljust(item.storage)
    if item.pic.kind != "9" or item.usage != "DISPLAY":
        raise ValueError(f"{item.name}: only DISPLAY numbers are written")
    number = Decimal(str(value))
    scaled = number.scaleb(item.pic.scale)
    if scaled != scaled.to_integral_value():
        raise ValueError(f"{item.name} holds {item.pic.scale} decimals, got {number}")
    if number < 0 and not item.pic.signed:
        raise ValueError(f"{item.name} is unsigned, got {number}")
    digits = str(abs(int(scaled)))
    if len(digits) > item.pic.digits:
        raise ValueError(f"{number} has too many digits for {item.name}")
    out = bytearray(digits.rjust(item.pic.digits, "0").encode())
    if number < 0:
        out[-1] = ord("p") + out[-1] - ord("0")
    return bytes(out)


def load(item: Item, data: bytes) -> Decimal | str:
    """The value of ``item`` from its bytes in a record (see :func:`store`)."""
    if item.pic is None or item.pic.kind == "X":
        return data.decode(errors="replace").rstrip()
    if item.pic.kind != "9" or item.usage != "DISPLAY":
        raise ValueError(f"{item.name}: only DISPLAY numbers are read")
    text = bytearray(data)
    negative = text[-1] in range(ord("p"), ord("y") + 1)
    if negative:
        text[-1] = ord("0") + text[-1] - ord("p")
    number = Decimal(int(text.decode())).scaleb(-item.pic.scale)
    return -number if negative else number
