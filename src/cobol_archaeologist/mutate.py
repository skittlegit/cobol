"""Mutation operators: planted drift, benign edits and real change events.

Written and committed before detection exists (A6), so the method cannot be
shaped around them. Sites are found on the tree-sitter parse, never by
searching text, and every mutant is one edit to a range of original lines.

**Drift operators** plant a defect a rule can catch:

| Operator | Edit | Drift it models |
| --- | --- | --- |
| ROR | a relational operator replaced (``>`` ↔ ``>=``, ``<`` ↔ ``<=``, flipped, ``=`` ↔ ``NOT =``) | D5 boundary, D2 |
| CR | a numeric literal or constant VALUE one unit up or down | D1 stale threshold, D5 |
| SDL | a statement replaced by CONTINUE | D2 missing check |
| NEG | a condition negated | D2, D3 |
| LOR | AND ↔ OR | D2 |
| AOR | ``+`` ↔ ``-``, ``*`` ↔ ``/`` in a COMPUTE | D1, D3 |
| THRU | an 88-level THRU bound one unit up or down | D5 |
| VTE | an entry dropped from an 88-level value list | D4 stale reference data |
| FLAG | a constant Y/N flag tested in a condition flipped | D6 dead compliance code |
| CON | one place of a value the code uses in several moved one unit (A15) | D3 contradiction |

CON is kept apart, in :data:`CONTRADICTION`: its edits are CR edits on
values that occur on more than one line, so the frozen A6 population is
unchanged, and two parts of the program then hold different versions of
the value.

**Benign edits** change no behaviour; no finding may follow from one:
CMT (a comment line), CASE (a code line in lower case), INDENT (a statement
moved right), PAREN (a condition in parentheses), MIRROR (``A > B`` as
``B < A``), WORD (``>`` as ``GREATER THAN``), CONT (a CONTINUE after a
statement).

**Change events** (:data:`EVENTS`) put back the value a rule had before a
real RBI change, so the program is right for the old version and wrong for
the new one.

An edit that would run past column 72 is skipped. Mutants that leave the
source unchanged, or duplicate another once normalised (case and spacing
outside literals), are dropped by :func:`dedupe`. Whether a mutant is
observable is decided apart from detection, by :func:`unobservable` (static)
and :func:`differs` (runs against the base program).
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from tree_sitter import Node

from cobol_archaeologist import dataflow
from cobol_archaeologist.cleaner import preprocess

AREA_END = 72  # last column of area B


@dataclass(frozen=True)
class Mutant:
    operator: str
    file: str  # name of the source file edited
    line: int  # first original line replaced (1-based)
    end: int  # last original line replaced
    before: str  # the original lines, joined by newlines
    after: str  # what replaces them: may be more lines, never fewer
    note: str = ""

    @property
    def id(self) -> str:
        key = f"{self.operator}|{self.file}|{self.line}|{self.end}|{self.after}"
        return hashlib.sha256(key.encode()).hexdigest()[:10]

    def to_json(self) -> dict:
        return {
            "id": self.id,
            "operator": self.operator,
            "file": self.file,
            "line": self.line,
            "end": self.end,
            "before": self.before,
            "after": self.after,
            "note": self.note,
        }


class Source:
    """One source file, a program or a copybook, with its parse."""

    _HEADER = (
        "       IDENTIFICATION DIVISION.\n       PROGRAM-ID. COPYBOOK.\n"
        "       DATA DIVISION.\n       WORKING-STORAGE SECTION.\n"
    )

    def __init__(self, text: str, name: str):
        self.text = text
        self.name = name
        self.lines = text.splitlines()
        self.copybook = "PROCEDURE DIVISION" not in text.upper() and (
            "DIVISION" not in text.upper()
        )
        parsed = (self._HEADER if self.copybook else "") + preprocess(text).text
        self.shift = 4 if self.copybook else 0
        self.tree = dataflow.parser().parse(parsed.encode())

    @classmethod
    def read(cls, path: Path) -> Source:
        return cls(
            Path(path).read_text(encoding="utf-8", errors="replace"), Path(path).name
        )

    def nodes(self, *types: str) -> Iterator[Node]:
        for node in dataflow.iter_nodes(self.tree.root_node):
            if node.type in types and node.start_point[0] >= self.shift:
                yield node

    def row(self, node: Node) -> int:
        """0-based row of ``node`` in the original lines."""
        return node.start_point[0] - self.shift

    def end_row(self, node: Node) -> int:
        return node.end_point[0] - self.shift

    def text_of(self, node: Node) -> str:
        return node.text.decode(errors="replace")

    def edit(
        self,
        operator: str,
        changes: list[tuple[int, int, int, int, str]],
        note: str = "",
        extra_after: dict[int, list[str]] | None = None,
    ) -> Mutant | None:
        """A mutant replacing each (row, col, end_row, end_col) span with its
        text; ``extra_after`` inserts whole lines after a row. Only the code
        area (columns 1-72) is edited; text past column 72 (sequence numbers)
        stays with its line. None if code would pass column 72 or nothing
        changes."""
        rows = [r for c in changes for r in (c[0], c[2])] + list(extra_after or {})
        first, last = min(rows), max(rows)
        original = self.lines[first : last + 1]
        new = [line[:AREA_END] for line in original]
        seq = [line[AREA_END:] for line in original]
        # Apply spans from the last to the first so columns stay valid.
        for row, col, end_row, end_col, text in sorted(changes, reverse=True):
            head = new[row - first][:col]
            tail = new[end_row - first][end_col:]
            new[row - first : end_row - first + 1] = [head + text + tail] + [
                "" for _ in range(end_row - row)
            ]
        if any(len(line.rstrip()) > AREA_END for line in new):
            return None
        out: list[str] = []
        for i, line in enumerate(new):
            code = line.rstrip()
            out.append(code.ljust(AREA_END) + seq[i] if seq[i] else code)
            out += (extra_after or {}).get(first + i, [])
        before = "\n".join(self.lines[first : last + 1])
        after = "\n".join(out)
        if after == before:
            return None
        return Mutant(operator, self.name, first + 1, last + 1, before, after, note)


def _span(src: Source, node: Node) -> tuple[int, int, int, int]:
    return src.row(node), node.start_point[1], src.end_row(node), node.end_point[1]


def _within_procedure(src: Source, node: Node) -> bool:
    up = node.parent
    while up is not None:
        if up.type == "procedure_division":
            return True
        up = up.parent
    return False


# ---------------------------------------------------------------- sites

_RELATIONS = ("eq", "ne", "gt", "lt", "ge", "le")
_SYMBOL = {"eq": "=", "ne": "NOT =", "gt": ">", "lt": "<", "ge": ">=", "le": "<="}
_WORDS = {
    "eq": "EQUAL TO",
    "ne": "NOT EQUAL TO",
    "gt": "GREATER THAN",
    "lt": "LESS THAN",
    "ge": "GREATER THAN OR EQUAL TO",
    "le": "LESS THAN OR EQUAL TO",
}
_MIRROR = {"eq": "eq", "ne": "ne", "gt": "lt", "lt": "gt", "ge": "le", "le": "ge"}
# The replacements ROR makes for each operator: the boundary shift, the
# flipped direction, and for equality its negation.
_ROR = {
    "gt": ("ge", "lt"),
    "ge": ("gt", "le"),
    "lt": ("le", "gt"),
    "le": ("lt", "ge"),
    "eq": ("ne",),
    "ne": ("eq",),
}
_STATEMENTS = (
    "move_statement",
    "compute_statement",
    "add_statement",
    "subtract_statement",
    "multiply_statement",
    "divide_statement",
    "set_statement",
    "initialize_statement",
    "perform_statement_call_proc",
)


def conditions(src: Source) -> list[Node]:
    """The condition of every IF, ELSE IF, WHEN and PERFORM UNTIL."""
    out = []
    for node in src.nodes(
        "if_header", "else_if_header", "when", "perform_option", "perform_varying"
    ):
        if node.type == "when" and not _under_evaluate_true(node):
            continue
        exprs = [c for c in node.children if c.type == "expr"]
        if exprs:
            out.append(exprs[-1])
    return out


def _under_evaluate_true(when: Node) -> bool:
    """Whether a WHEN belongs to EVALUATE TRUE, so its object is a condition.
    The parser makes WHEN a sibling of its EVALUATE header, so the header is
    the nearest one before it not closed by an END-EVALUATE."""
    depth = 0
    sib = when.prev_sibling
    while sib is not None:
        if sib.type == "END_EVALUATE":
            depth += 1
        elif sib.type == "evaluate_header":
            if depth == 0:
                text = sib.text.decode(errors="replace").strip()
                return re.fullmatch(r"EVALUATE\s+TRUE", text, re.IGNORECASE) is not None
            depth -= 1
        sib = sib.prev_sibling
    return False


def _inside(node: Node, roots: list[Node]) -> bool:
    return any(
        r.start_byte <= node.start_byte and node.end_byte <= r.end_byte for r in roots
    )


def relations(src: Source) -> list[Node]:
    roots = conditions(src)
    return [n for n in src.nodes(*_RELATIONS) if _inside(n, roots)]


def _operands(rel: Node) -> tuple[Node, Node] | None:
    """The simple left and right operands of a relation, if both are."""
    left, right = rel.prev_sibling, rel.next_sibling
    simple = ("qualified_word", "number", "string")
    if (
        left is None
        or right is None
        or left.type not in simple
        or right.type not in simple
    ):
        return None
    if rel.parent is None or len(rel.parent.children) != 3:
        return None
    return left, right


def _numbers(src: Source) -> list[Node]:
    """Numeric literals in procedure statements and conditions."""
    return [
        n
        for n in src.nodes("number")
        if _within_procedure(src, n) and n.parent is not None
    ]


def _value_numbers(src: Source) -> list[Node]:
    """Numbers in the VALUE clause of an elementary item (not an 88 level)."""
    out = []
    for desc in src.nodes("data_description"):
        level = next((c for c in desc.children if c.type == "level_number"), None)
        if level is None or src.text_of(level).strip() == "88":
            continue
        for clause in (c for c in desc.children if c.type == "value_clause"):
            out += [n for n in dataflow.iter_nodes(clause) if n.type == "number"]
    return out


def _step(text: str) -> Decimal:
    digits = text.strip().lstrip("+-")
    return (
        Decimal(1).scaleb(-len(digits.split(".")[1])) if "." in digits else Decimal(1)
    )


def _shift(text: str, by: int) -> str | None:
    """``text`` (a COBOL number) moved ``by`` units of its last digit,
    keeping its form; None below zero for an unsigned literal."""
    value = Decimal(text.strip()) + by * _step(text)
    if value < 0 and not text.strip().startswith("-"):
        return None
    places = len(text.split(".")[1]) if "." in text else 0
    out = f"{value:.{places}f}"
    if text.startswith(".") and out.startswith("0."):
        out = out[1:]
    return out


# ------------------------------------------------------------ operators


def ror(src: Source) -> Iterator[Mutant]:
    for rel in relations(src):
        for new in _ROR[rel.type]:
            yield src.edit(
                "ROR",
                [(*_span(src, rel), _SYMBOL[new])],
                f"{src.text_of(rel)} -> {_SYMBOL[new]}",
            )


def cr(src: Source) -> Iterator[Mutant]:
    for num in _numbers(src) + _value_numbers(src):
        text = src.text_of(num)
        for by in (1, -1):
            new = _shift(text, by)
            if new is not None:
                yield src.edit("CR", [(*_span(src, num), new)], f"{text} -> {new}")


def con(src: Source) -> Iterator[Mutant]:
    """Each occurrence of a value other than 0 and 1 that occurs, as a
    procedure literal or a VALUE, on two or more lines, moved one unit up or
    down while the others stay."""
    nums = _numbers(src) + _value_numbers(src)
    lines: dict[Decimal, set[int]] = {}
    for num in nums:
        value = Decimal(src.text_of(num).strip())
        lines.setdefault(value, set()).add(_span(src, num)[0])
    for num in nums:
        text = src.text_of(num)
        value = Decimal(text.strip())
        if value in (0, 1) or len(lines[value]) < 2:
            continue
        for by in (1, -1):
            new = _shift(text, by)
            if new is not None:
                yield src.edit(
                    "CON",
                    [(*_span(src, num), new)],
                    f"{text} -> {new}, its other {len(lines[value]) - 1} kept",
                )


def sdl(src: Source) -> Iterator[Mutant]:
    for stmt in src.nodes(*_STATEMENTS):
        if _within_procedure(src, stmt):
            yield src.edit(
                "SDL",
                [(*_span(src, stmt), "CONTINUE")],
                src.text_of(stmt).split("\n")[0].strip(),
            )


def neg(src: Source) -> Iterator[Mutant]:
    for cond in conditions(src):
        row, col, end_row, end_col = _span(src, cond)
        changes = [
            (end_row, end_col, end_row, end_col, ")"),
            (row, col, row, col, "NOT ("),
        ]
        yield src.edit("NEG", changes, src.text_of(cond).split("\n")[0].strip())


def lor(src: Source) -> Iterator[Mutant]:
    roots = conditions(src)
    for tok in src.nodes("AND", "OR"):
        if _inside(tok, roots):
            new = "OR" if tok.type == "AND" else "AND"
            yield src.edit("LOR", [(*_span(src, tok), new)], f"{tok.type} -> {new}")


def aor(src: Source) -> Iterator[Mutant]:
    swap = {"+": "-", "-": "+", "*": "/", "/": "*"}
    for comp in src.nodes("compute_statement"):
        for expr in (c for c in comp.children if c.type == "expr"):
            for tok in dataflow.iter_nodes(expr):
                if tok.type in swap and tok.child_count == 0:
                    yield src.edit(
                        "AOR",
                        [(*_span(src, tok), swap[tok.type])],
                        f"{tok.type} -> {swap[tok.type]}",
                    )


def thru(src: Source) -> Iterator[Mutant]:
    for item in src.nodes("value_item"):
        kids = [c for c in item.children if c.type != "comment"]
        if not any(c.type in ("THRU", "THROUGH") for c in kids):
            continue
        for bound in (c for c in kids if c.type == "number"):
            text = src.text_of(bound)
            for by in (1, -1):
                new = _shift(text, by)
                if new is not None:
                    yield src.edit(
                        "THRU", [(*_span(src, bound), new)], f"{text} -> {new}"
                    )


def vte(src: Source) -> Iterator[Mutant]:
    for clause in src.nodes("value_clause"):
        desc = clause.parent
        level = next((c for c in desc.children if c.type == "level_number"), None)
        if level is None or src.text_of(level).strip() != "88":
            continue
        items = [c for c in clause.children if c.type == "value_item"]
        if len(items) < 2:
            continue
        for i, item in enumerate(items):
            # Remove the item and the space before it (after it, for the first).
            nxt = items[i + 1] if i + 1 < len(items) else None
            if nxt is not None:
                span = (
                    src.row(item),
                    item.start_point[1],
                    src.row(nxt),
                    nxt.start_point[1],
                )
            else:
                prev = items[i - 1]
                span = (
                    src.end_row(prev),
                    prev.end_point[1],
                    src.end_row(item),
                    item.end_point[1],
                )
            yield src.edit("VTE", [(*span, "")], f"drop {src.text_of(item)}")


_FLAG = {"'Y'": "'N'", "'N'": "'Y'", '"Y"': '"N"', '"N"': '"Y"'}


def flag(src: Source, constants: set[str] | None = None) -> Iterator[Mutant]:
    """Flip the VALUE of a one-character Y/N field. With ``constants`` (the
    fields no statement writes, from static analysis), only those."""
    for desc in src.nodes("data_description"):
        name = next((c for c in desc.children if c.type == "entry_name"), None)
        if name is None or (
            constants is not None and src.text_of(name).upper() not in constants
        ):
            continue
        for clause in (c for c in desc.children if c.type == "value_clause"):
            for lit in (n for n in dataflow.iter_nodes(clause) if n.type == "string"):
                text = src.text_of(lit)
                if text.upper() in _FLAG:
                    yield src.edit(
                        "FLAG",
                        [(*_span(src, lit), _FLAG[text.upper()])],
                        f"{src.text_of(name)} {text} -> {_FLAG[text.upper()]}",
                    )


# ---------------------------------------------------------- benign edits


def _statement_rows(src: Source) -> list[int]:
    return sorted(
        {
            src.row(s)
            for s in src.nodes(*_STATEMENTS, "display_statement", "accept_statement")
            if _within_procedure(src, s)
        }
    )


def cmt(src: Source) -> Iterator[Mutant]:
    for row in _statement_rows(src):
        yield src.edit(
            "CMT",
            [(row, 0, row, 0, "")],
            "comment line",
            extra_after={row - 1: ["      * Reviewed for the 2025 Directions."]}
            if row > 0
            else None,
        )


_LITERAL = re.compile(r"'[^']*'|\"[^\"]*\"")


def case(src: Source) -> Iterator[Mutant]:
    for row in _statement_rows(src):
        line = src.lines[row]
        code = line[7:AREA_END]
        parts = _LITERAL.split(code)
        lits = _LITERAL.findall(code)
        lowered = "".join(
            p.lower() + (lits[i] if i < len(lits) else "") for i, p in enumerate(parts)
        )
        yield src.edit(
            "CASE", [(row, 7, row, min(len(line), AREA_END), lowered)], "lower case"
        )


def indent(src: Source) -> Iterator[Mutant]:
    for row in _statement_rows(src):
        line = src.lines[row]
        start = len(line) - len(line.lstrip())
        yield src.edit("INDENT", [(row, start, row, start, "    ")], "indented")


def paren(src: Source) -> Iterator[Mutant]:
    for cond in conditions(src):
        row, col, end_row, end_col = _span(src, cond)
        yield src.edit(
            "PAREN",
            [(end_row, end_col, end_row, end_col, ")"), (row, col, row, col, "(")],
            "parenthesised",
        )


def mirror(src: Source) -> Iterator[Mutant]:
    for rel in relations(src):
        ops = _operands(rel)
        if ops is None or src.row(ops[0]) != src.end_row(ops[1]):
            continue
        left, right = ops
        text = f"{src.text_of(right)} {_SYMBOL[_MIRROR[rel.type]]} {src.text_of(left)}"
        row = src.row(left)
        yield src.edit(
            "MIRROR",
            [(row, left.start_point[1], row, right.end_point[1], text)],
            "operands swapped",
        )


def word(src: Source) -> Iterator[Mutant]:
    for rel in relations(src):
        text = src.text_of(rel).strip()
        if text in _SYMBOL.values():
            yield src.edit(
                "WORD", [(*_span(src, rel), _WORDS[rel.type])], f"{text} in words"
            )


def cont(src: Source) -> Iterator[Mutant]:
    for stmt in src.nodes(*_STATEMENTS):
        if not _within_procedure(src, stmt):
            continue
        row = src.end_row(stmt)
        line = src.lines[row]
        after = line[stmt.end_point[1] :].strip()
        if after not in ("", "."):
            continue  # something else follows on the line
        pad = " " * stmt.start_point[1]
        yield src.edit(
            "CONT",
            [(row, 0, row, 0, "")],
            "CONTINUE added",
            extra_after={row: [pad + "CONTINUE"]},
        )


Operator = Callable[[Source], Iterator[Mutant | None]]

DRIFT: dict[str, Operator] = {
    "ROR": ror,
    "CR": cr,
    "SDL": sdl,
    "NEG": neg,
    "LOR": lor,
    "AOR": aor,
    "THRU": thru,
    "VTE": vte,
    "FLAG": flag,
}
CONTRADICTION: dict[str, Operator] = {"CON": con}
BENIGN: dict[str, Operator] = {
    "CMT": cmt,
    "CASE": case,
    "INDENT": indent,
    "PAREN": paren,
    "MIRROR": mirror,
    "WORD": word,
    "CONT": cont,
}


def mutants(src: Source, operators: dict[str, Operator]) -> list[Mutant]:
    """Every mutant the operators make on ``src``, duplicates removed. Benign
    edits are only style, so they are compared as written, not normalised."""
    found = [m for op in operators.values() for m in op(src) if m is not None]
    return dedupe(src, found, normalised=operators is not BENIGN)


# ------------------------------------------------------- change events


@dataclass(frozen=True)
class Event:
    """A real RBI change. A program right for the old version is made by
    putting back ``old`` where the program holds ``new``."""

    rule: str
    effective: str  # date the new version took effect
    new: str
    old: str
    what: str


EVENTS: tuple[Event, ...] = (
    Event(
        "bo-partnership",
        "2023-10-17",
        "10",
        "15",
        "KYC amendment of 2023-10-17: a partnership's beneficial owner holds "
        "more than 10% of capital or profits, not 15%.",
    ),
    Event(
        "ckycr-update",
        "2024-11-06",
        "7",
        "",
        "KYC amendment of 2024-11-06: updated KYC information goes to the "
        "CKYCR within seven days; before, no period was set. Put back by "
        "deleting the check (SDL on the statement it guards).",
    ),
    Event(
        "grievance-ombudsman",
        "2024-03-07",
        "30",
        "",
        "Card MD as updated 2024-03-07: the Ombudsman may be approached after "
        "30 days, not one month. Put back by counting one calendar month.",
    ),
    Event(
        "ovd-list",
        "2019-05-29",
        "ADH",
        "",
        "KYC amendment of 2019-05-29: proof of possession of Aadhaar became an "
        "OVD. Put back by dropping it from the list (VTE).",
    ),
    Event(
        "interest-base",
        "2024-03-07",
        "",
        "",
        "Card MD as updated 2024-03-07: interest only on the outstanding amount "
        "adjusted for payments, refunds and reversals. Put back by charging on "
        "the unadjusted amount (SDL of the adjustment).",
    ),
    Event(
        "total-amount-due",
        "2024-03-07",
        "",
        "",
        "Card MD as updated 2024-03-07: the Total Amount Due is net of credits "
        "in the cycle. Put back by not netting them (SDL).",
    ),
)


def event(src: Source, ev: Event) -> Iterator[Mutant]:
    """The program as written for the version before ``ev``, where the change
    is a value: each literal or VALUE equal to ``new`` becomes ``old``."""
    if not (ev.new and ev.old):
        return
    for num in _numbers(src) + _value_numbers(src):
        text = src.text_of(num)
        if Decimal(text) == Decimal(ev.new):
            places = len(text.split(".")[1]) if "." in text else 0
            old = f"{Decimal(ev.old):.{places}f}"
            yield src.edit(
                "EVENT",
                [(*_span(src, num), old)],
                f"{ev.rule} before {ev.effective}: {text} -> {old}",
            )


# ------------------------------------------- applying, normalising, dedupe


def apply(text: str, m: Mutant) -> str:
    """``text`` with ``m`` applied. Raises if the lines differ from ``before``."""
    lines = text.splitlines()
    if "\n".join(lines[m.line - 1 : m.end]) != m.before:
        raise ValueError(f"{m.id}: lines {m.line}-{m.end} are not what it edits")
    out = lines[: m.line - 1] + m.after.split("\n") + lines[m.end :]
    return "\n".join(out) + "\n"


def normalise(text: str) -> str:
    """Source as the compiler sees it: comments and sequence areas gone, case
    folded and spacing collapsed outside literals."""
    out = []
    for line in preprocess(text).text.splitlines():
        code = line[7:AREA_END] if len(line) > 7 else ""
        parts = _LITERAL.split(code)
        lits = _LITERAL.findall(code)
        folded = "".join(
            re.sub(r"\s+", " ", p.upper()) + (lits[i] if i < len(lits) else "")
            for i, p in enumerate(parts)
        ).strip()
        if folded:
            out.append(folded)
    return "\n".join(out)


def dedupe(src: Source, found: list[Mutant], normalised: bool = True) -> list[Mutant]:
    """Drop mutants equal to the source or to an earlier mutant, compared once
    normalised (or as written, for benign edits)."""
    key_of = normalise if normalised else (lambda text: text)
    seen = {key_of(src.text)}
    out = []
    for m in found:
        key = key_of(apply(src.text, m))
        if key in seen:
            continue
        seen.add(key)
        out.append(m)
    return out


# ------------------------------------------------------------ observability


def unobservable(analysis, m: Mutant) -> str | None:
    """Why ``m`` cannot change what the program prints, by static analysis
    alone, or None. ``analysis`` is the base program's ``static.Analysis``."""
    if m.file != analysis.path.name:
        return None
    lines = range(m.line, m.end + 1)
    if all(analysis.never_runs(line) for line in lines):
        return "in code that never runs"
    return None


def differs(
    base_run: Callable[[list[str]], str],
    mutant_run: Callable[[list[str]], str],
    inputs: list[list[str]],
) -> list[str] | None:
    """The first input on which the mutant prints something else than the
    base, or None if no input in ``inputs`` shows a difference."""
    for lines in inputs:
        if base_run(lines) != mutant_run(lines):
            return lines
    return None
