"""Files a program reads and writes, built and read back with GnuCOBOL itself.

``definitions`` reads each file's SELECT clause and FD: the name it is
assigned to, its organisation, the record length and the record keys.
``prepare`` turns records into the bytes the program expects in its run
directory: record-sequential files as fixed-length records, line-sequential
files as lines, and indexed files written by a generated loader program, so
the indexed format is whatever this GnuCOBOL's file handler uses. ``read``
turns a run's files back into records, indexed ones through a generated
unloader that reads them in key order.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

from cobol_archaeologist import cobc
from cobol_archaeologist.cleaner import preprocess
from cobol_archaeologist.copybooks import expand
from cobol_archaeologist.layout import Item, fields, offsets


@dataclass(frozen=True)
class Key:
    name: str
    offset: int
    length: int
    duplicates: bool = False


@dataclass(frozen=True)
class FileDef:
    select: str  # the file name in the program
    assign: str  # the name in its run directory (the DD name)
    organization: str  # sequential, line sequential, indexed, relative
    access: str  # sequential, random, dynamic
    length: int  # bytes in the longest record
    records: tuple[str, ...] = ()  # 01-level record names
    key: Key | None = None
    alternates: tuple[Key, ...] = ()
    status: str | None = None
    items: dict[str, tuple[int, int]] = field(default_factory=dict, compare=False)


def _code(source: str) -> list[str]:
    """Code area of each line, comments blanked, line numbers kept."""
    out = []
    for raw in preprocess(source).text.splitlines():
        if len(raw) > 6 and raw[6] in "*/":
            out.append("")
        else:
            out.append(raw[7:72] if len(raw) > 7 else "")
    return out


_SELECT = re.compile(
    r"\bSELECT\s+(?:OPTIONAL\s+)?([A-Z0-9-]+)\s+(.*)", re.IGNORECASE | re.DOTALL
)
_CLAUSES = {
    "assign": re.compile(
        r"\bASSIGN\s+(?:TO\s+)?(?:EXTERNAL\s+)?('[^']*'|\"[^\"]*\"|\S+)", re.IGNORECASE
    ),
    "organization": re.compile(
        r"\bORGANIZATION\s+(?:IS\s+)?(LINE\s+SEQUENTIAL|RECORD\s+SEQUENTIAL|SEQUENTIAL|INDEXED|RELATIVE)",
        re.IGNORECASE,
    ),
    "access": re.compile(
        r"\bACCESS\s+(?:MODE\s+)?(?:IS\s+)?(SEQUENTIAL|RANDOM|DYNAMIC)", re.IGNORECASE
    ),
    "key": re.compile(
        r"(?<!ALTERNATE\s)\bRECORD\s+KEY\s+(?:IS\s+)?([A-Z0-9-]+)", re.IGNORECASE
    ),
    "status": re.compile(r"\bFILE\s+STATUS\s+(?:IS\s+)?([A-Z0-9-]+)", re.IGNORECASE),
}
_ALTERNATE = re.compile(
    r"\bALTERNATE\s+RECORD\s+KEY\s+(?:IS\s+)?([A-Z0-9-]+)(\s+WITH\s+DUPLICATES)?",
    re.IGNORECASE,
)
_FD = re.compile(r"^\s*(?:FD|SD)\s+([A-Z0-9-]+)", re.IGNORECASE)
_END_OF_FILES = re.compile(
    r"^\s*(WORKING-STORAGE|LOCAL-STORAGE|LINKAGE|REPORT|SCREEN)\s+SECTION|^\s*PROCEDURE\s+DIVISION",
    re.IGNORECASE,
)


def _statements(lines: list[str]) -> list[str]:
    """FILE-CONTROL text split into sentences, ignoring periods in literals."""
    text = " ".join(lines)
    start = re.search(r"\bFILE-CONTROL\s*\.", text, re.IGNORECASE)
    if start is None:
        return []
    end = re.search(
        r"\b(I-O-CONTROL|DATA\s+DIVISION)\b", text[start.end() :], re.IGNORECASE
    )
    body = text[start.end() : start.end() + end.start() if end else len(text)]
    parts = re.findall(r"(?:'[^']*'|\"[^\"]*\"|[^.'\"])+", body)
    return [p.strip() for p in parts if p.strip()]


def _fd_blocks(lines: list[str]) -> dict[str, list[str]]:
    """The data entries under each FD, by file name."""
    blocks: dict[str, list[str]] = {}
    current: str | None = None
    for line in lines:
        if _END_OF_FILES.search(line):
            current = None
            continue
        if match := _FD.match(line):
            current = match[1].upper()
            blocks[current] = []
            continue
        if current is not None:
            blocks[current].append(line)
    return blocks


def _records(block: list[str]) -> list[Item]:
    """01-level records of an FD block (header clauses skipped)."""
    first = next(
        (i for i, line in enumerate(block) if re.match(r"\s*\d{1,2}\s", line)), None
    )
    if first is None:
        return []
    source = "\n".join(
        ["       DATA DIVISION."]
        + ["       " + line for line in block[first:]]
        + ["       PROCEDURE DIVISION."]
    )
    return [item for item in fields(source).values() if item.level == 1]


def definitions(source: str, copybooks: list[Path] | None = None) -> dict[str, FileDef]:
    """Every file the program selects, by its SELECT name."""
    if copybooks:
        source = expand(source, copybooks).text
    lines = _code(source)
    blocks = _fd_blocks(lines)
    found: dict[str, FileDef] = {}
    for sentence in _statements(lines):
        match = _SELECT.search(sentence)
        if match is None:
            continue
        select, rest = match[1].upper(), match[2]
        got = {
            k: (m[1] if (m := rx.search(rest)) else None) for k, rx in _CLAUSES.items()
        }
        assign = (got["assign"] or select).strip("'\"")
        organization = " ".join((got["organization"] or "sequential").lower().split())
        if organization == "record sequential":
            organization = "sequential"
        records = _records(blocks.get(select, []))
        where: dict[str, tuple[int, int]] = {}
        for record in records:
            where.update(offsets(record))
        length = max((r.storage for r in records), default=0)
        primary = _key(select, where, got["key"]) if got["key"] else None
        found[select] = FileDef(
            select=select,
            assign=assign,
            organization=organization,
            access=(got["access"] or "sequential").lower(),
            length=length,
            records=tuple(r.name for r in records),
            key=primary,
            alternates=tuple(
                _key(select, where, m[1], bool(m[2])) for m in _ALTERNATE.finditer(rest)
            ),
            status=got["status"].upper() if got["status"] else None,
            items=where,
        )
    return found


def _key(
    select: str, where: dict[str, tuple[int, int]], name: str, duplicates: bool = False
) -> Key:
    name = name.upper()
    if name not in where:
        raise ValueError(f"{select}: key {name} is not in its record")
    return Key(name, *where[name], duplicates)


# ------------------------------------------------------------ building files


def fixed(records: list[bytes], length: int) -> bytes:
    """Record-sequential bytes: each record padded with spaces to ``length``."""
    out = bytearray()
    for record in records:
        if len(record) > length:
            raise ValueError(f"record of {len(record)} bytes exceeds {length}")
        out += record.ljust(length, b" ")
    return bytes(out)


def text_records(text: bytes) -> list[bytes]:
    """Records from a text file of one record per line (CR LF or LF)."""
    return [line.rstrip(b"\r") for line in text.split(b"\n") if line.rstrip(b"\r")]


# IBM signed zoned decimal keeps the sign in the zone of the last byte. Data
# converted from EBCDIC character by character shows it as '{' 'A'-'I' (+0 to
# +9) and '}' 'J'-'R' (-0 to -9). GnuCOBOL's ASCII form is a plain digit for
# plus and 'p'-'y' for minus.
_OVERPUNCH = {
    ord("{"): ord("0"),
    ord("}"): ord("p"),
    **{ord("A") + i: ord("1") + i for i in range(9)},
    **{ord("J") + i: ord("q") + i for i in range(9)},
}


def native_signs(record: bytes, layout: Item) -> bytes:
    """``record`` with every signed DISPLAY number in ``layout`` changed from
    EBCDIC-style overpunch to GnuCOBOL's ASCII form."""
    out = bytearray(record)

    def walk(item: Item, at: int) -> None:
        if item.pic is not None:
            if item.pic.kind == "9" and item.pic.signed and item.usage == "DISPLAY":
                for n in range(item.occurs):
                    last = at + (n + 1) * item.storage - 1
                    if last < len(out) and out[last] in _OVERPUNCH:
                        out[last] = _OVERPUNCH[out[last]]
            return
        here = at
        for child in item.children:
            if child.redefines is None:
                for n in range(child.occurs if child.children else 1):
                    walk(child, here + n * child.storage)
                here += child.storage * child.occurs

    walk(layout, 0)
    return bytes(out)


LOADER_DIR = cobc.CACHE_DIR.parent / "loaders"


def _key_layout(defn: FileDef) -> tuple[list[str], list[str]]:
    """FD record entries giving each key its place, and the key clauses."""
    keys = [k for k in (defn.key, *defn.alternates) if k is not None]
    entries = [f"       01  REC-ALL PIC X({defn.length})."]
    clauses = []
    for i, k in enumerate(keys):
        entries.append(f"       01  REC-K{i}.")
        if k.offset:
            entries.append(f"           05  FILLER PIC X({k.offset}).")
        entries.append(f"           05  KEY-{i} PIC X({k.length}).")
        rest = defn.length - k.offset - k.length
        if rest:
            entries.append(f"           05  FILLER PIC X({rest}).")
        if i == 0:
            clauses.append(f"               RECORD KEY IS KEY-{i}")
        else:
            dup = " WITH DUPLICATES" if k.duplicates else ""
            clauses.append(f"               ALTERNATE RECORD KEY IS KEY-{i}{dup}")
    return entries, clauses


def _program(name: str, defn: FileDef, load: bool) -> str:
    entries, clauses = _key_layout(defn)
    indexed = [
        f"           SELECT IDX-FILE ASSIGN TO '{defn.assign}'",
        "               ORGANIZATION IS INDEXED",
        f"               ACCESS MODE IS {'RANDOM' if load else 'SEQUENTIAL'}",
        *clauses,
        "               FILE STATUS IS WS-IDX.",
    ]
    flat = [
        f"           SELECT FLAT-FILE ASSIGN TO '{'LOADIN' if load else 'UNLOADOUT'}'",
        "               ORGANIZATION IS SEQUENTIAL",
        "               FILE STATUS IS WS-FLAT.",
    ]
    if load:
        body = [
            "           OPEN INPUT FLAT-FILE OUTPUT IDX-FILE",
            "           PERFORM UNTIL WS-FLAT NOT = '00'",
            "              READ FLAT-FILE",
            "              IF WS-FLAT = '00'",
            "                 WRITE REC-ALL FROM FLAT-REC",
            "                 IF WS-IDX NOT = '00' AND WS-IDX NOT = '02'",
            "                    DISPLAY 'LOAD FAILED ' WS-IDX",
            "                    MOVE 8 TO RETURN-CODE",
            "                 END-IF",
            "              END-IF",
            "           END-PERFORM",
        ]
    else:
        body = [
            "           OPEN INPUT IDX-FILE OUTPUT FLAT-FILE",
            "           PERFORM UNTIL WS-IDX NOT = '00' AND WS-IDX NOT = '02'",
            "              READ IDX-FILE NEXT",
            "              IF WS-IDX = '00' OR WS-IDX = '02'",
            "                 WRITE FLAT-REC FROM REC-ALL",
            "              END-IF",
            "           END-PERFORM",
        ]
    return "\n".join(
        [
            "       IDENTIFICATION DIVISION.",
            f"       PROGRAM-ID. {name}.",
            "       ENVIRONMENT DIVISION.",
            "       INPUT-OUTPUT SECTION.",
            "       FILE-CONTROL.",
            *(flat + indexed),
            "       DATA DIVISION.",
            "       FILE SECTION.",
            "       FD  FLAT-FILE.",
            f"       01  FLAT-REC PIC X({defn.length}).",
            "       FD  IDX-FILE.",
            *entries,
            "       WORKING-STORAGE SECTION.",
            "       01  WS-FLAT PIC XX VALUE '00'.",
            "       01  WS-IDX PIC XX VALUE '00'.",
            "       PROCEDURE DIVISION.",
            *body,
            "           CLOSE FLAT-FILE IDX-FILE",
            "           STOP RUN.",
            "",
        ]
    )


def _build(defn: FileDef, load: bool) -> cobc.Build:
    text = _program("LOADIDX" if load else "UNLOADIX", defn, load)
    LOADER_DIR.mkdir(parents=True, exist_ok=True)
    path = LOADER_DIR / f"{hashlib.sha256(text.encode()).hexdigest()[:16]}.cbl"
    if not path.is_file():
        path.write_text(text, encoding="utf-8")
    build = cobc.compile_program(path)
    if not build.ok:
        raise RuntimeError(
            f"loader for {defn.select} does not compile: {build.messages}"
        )
    return build


def indexed(defn: FileDef, records: list[bytes]) -> dict[str, bytes]:
    """The files GnuCOBOL writes for an indexed file holding ``records``."""
    if defn.key is None:
        raise ValueError(f"{defn.select} has no record key")
    run = cobc.run(
        _build(defn, load=True), files={"LOADIN": fixed(records, defn.length)}
    )
    if run.exit_code != 0 or "LOAD FAILED" in run.stdout:
        raise ValueError(f"loading {defn.select} failed: {run.stdout.strip()}")
    return {name: data for name, data in run.files.items() if name != "LOADIN"}


def prepare(
    defs: dict[str, FileDef], records: dict[str, list[bytes]]
) -> dict[str, bytes]:
    """Run-directory files holding ``records`` (by SELECT name). Every other
    file is created empty, since a program may open it for INPUT or I-O and
    GnuCOBOL refuses a missing one (status 35); OUTPUT replaces it anyway."""
    out: dict[str, bytes] = {}
    records = {
        **{s: [] for s, d in defs.items() if d.organization != "indexed" or d.key},
        **records,
    }
    for select, rows in records.items():
        defn = defs[select]
        if defn.organization == "indexed":
            out.update(indexed(defn, rows))
        elif defn.organization == "line sequential":
            out[defn.assign] = b"".join(row + b"\n" for row in rows)
        elif defn.organization == "sequential":
            out[defn.assign] = fixed(rows, defn.length)
        else:
            raise ValueError(f"{select}: {defn.organization} files are not supported")
    return out


def read(defn: FileDef, files: dict[str, bytes]) -> list[bytes]:
    """The records of ``defn`` in a run's files ([] if it was not written)."""
    if defn.organization == "indexed":
        present = {
            k: v
            for k, v in files.items()
            if k == defn.assign or k.startswith(defn.assign + ".")
        }
        if not present:
            return []
        run = cobc.run(_build(defn, load=False), files=present)
        data = run.files.get("UNLOADOUT", b"")
    else:
        data = files.get(defn.assign, b"")
    if defn.organization == "line sequential":
        return [line for line in data.split(b"\n") if line]
    return [data[i : i + defn.length] for i in range(0, len(data), defn.length)]
