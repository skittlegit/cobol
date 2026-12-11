"""What detection takes from static analysis of one program.

- **Reachability (D6).** Branches whose condition is decided by constants
  alone (``never``), and the paragraphs control can reach from the program's
  entry through PERFORM (with THRU ranges), GO TO and fall-through, leaving out
  those in a branch that never runs. Code outside both can never run. Traces
  must agree: every paragraph and statement a run reaches is statically
  reachable (``tests/test_static.py``).
- **Dependence (D2).** Whether an output field depends on a field, through data
  and control: a backward slice that also follows the PERFORMs and GO TOs that
  lead into a paragraph and the conditions guarding them, and treats a group,
  its parts and REDEFINES of either as the same storage. The slice errs towards
  dependence, so "does not depend" is the claim to trust; its limits are that
  subscripts and CALL arguments are not followed.
- **Constants.** Fields with a VALUE that no statement writes, with the value.
- **Binding suggestions.** The fields the program ACCEPTs, in order, and the
  fields it DISPLAYs with the label printed before each, cited by line.

Static analysis only suggests and supports; every finding is still a run.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from functools import cached_property
from pathlib import Path

from cobol_archaeologist import dataflow, slicer
from cobol_archaeologist.cleaner import preprocess
from cobol_archaeologist.copybooks import expand
from cobol_archaeologist.layout import Item, fields
from cobol_archaeologist.paragraphs import Program, Statement, parse_program

PREAMBLE = "<preamble>"
_TRANSFER = re.compile(
    r"\b(GOBACK|STOP\s+RUN|EXIT\s+PROGRAM)\b|\bGO\s+TO\b", re.IGNORECASE
)


@dataclass(frozen=True)
class Site:
    """A field read or printed by the program, at a line of its source."""

    field: str
    line: int
    label: str = ""


@dataclass(frozen=True)
class Branch:
    """Code that can never run: the THEN or ELSE of the IF at ``line``, or the
    WHEN at ``line``, because ``condition`` is always ``value``."""

    line: int
    condition: str
    value: bool
    lines: tuple[int, int]  # the first and last line that never run


@dataclass(frozen=True)
class Constant:
    field: str
    value: str
    line: int
    file: str = ""


def _walk(statements: list[Statement]):
    for stmt in statements:
        yield stmt
        yield from _walk(stmt.children)


class Analysis:
    def __init__(self, path: Path, include: list[Path] | None = None):
        self.path = Path(path)
        self.include = [self.path.parent, *(include or [])]
        self.program: Program = parse_program(self.path, include_preamble=True)
        self.source = self.path.read_text(encoding="utf-8", errors="replace")
        self._lines = self.source.splitlines()

    # -- reachability ---------------------------------------------------

    @cached_property
    def paragraphs(self) -> list[str]:
        """Paragraph names in source order; ``<preamble>`` first if present."""
        return [p.span.name for p in self.program.paragraphs]

    def _covered(self, target: str, thru: str | None) -> list[str]:
        """The paragraphs a PERFORM or GO TO of ``target`` (THRU ``thru``) enters."""
        names = [n.upper() for n in self.paragraphs]
        if target.upper() not in names:
            return []
        start = names.index(target.upper())
        if thru is None or thru.upper() not in names:
            return [self.paragraphs[start]]
        end = names.index(thru.upper())
        return self.paragraphs[start : end + 1]

    @cached_property
    def callers(self) -> dict[str, list[Statement]]:
        """Paragraph -> the PERFORM and GO TO statements that enter it."""
        out: dict[str, list[Statement]] = {}
        for para in self.program.paragraphs:
            for stmt in _walk(para.statements):
                if stmt.kind in ("PERFORM_CALL", "GOTO") and stmt.target:
                    for name in self._covered(stmt.target, stmt.thru_target):
                        out.setdefault(name, []).append(stmt)
        return out

    def _falls_through(self, index: int) -> bool:
        """Whether control can run off the end of paragraph ``index``."""
        para = self.program.paragraphs[index]
        if not para.statements:
            return True
        last = para.statements[-1]
        if last.kind == "GOTO":
            return False
        if last.kind != "OTHER":
            return True
        text = " ".join(self._lines[last.ref.line_start - 1 : last.ref.line_end])
        return not _TRANSFER.search(text)

    @cached_property
    def reachable(self) -> set[str]:
        """Paragraphs control can reach from the entry.

        A paragraph entered as the last of a PERFORM range returns at its end;
        only one entered by flow (the entry, GO TO or falling off the previous
        paragraph) can fall through into the next.
        """
        if not self.paragraphs:
            return set()
        # (paragraph, entered by flow) -> what it leads to, in the same form
        edges: dict[str, list[tuple[str, bool]]] = {}
        for para in self.program.paragraphs:
            for stmt in _walk(para.statements):
                if (
                    stmt.kind not in ("PERFORM_CALL", "GOTO")
                    or not stmt.target
                    or self._in_never_branch(stmt.ref.line_start)
                ):
                    continue
                covered = self._covered(stmt.target, stmt.thru_target)
                if stmt.kind == "GOTO":
                    nxt = [(n, True) for n in covered]
                else:
                    nxt = [(n, False) for n in covered]
                edges.setdefault(para.span.name, []).extend(nxt)
        index = {name: i for i, name in enumerate(self.paragraphs)}
        seen: set[tuple[str, bool]] = set()
        frontier = [(self.paragraphs[0], True)]
        while frontier:
            node = frontier.pop()
            if node in seen:
                continue
            seen.add(node)
            name, flowing = node
            frontier.extend(edges.get(name, []))
            i = index[name]
            if flowing and i + 1 < len(self.paragraphs) and self._falls_through(i):
                frontier.append((self.paragraphs[i + 1], True))
        return {name for name, _ in seen}

    def entered(self, steps) -> set[str]:
        """The paragraphs of this program that a trace entered. GnuCOBOL names
        the unnamed paragraph that opens the PROCEDURE DIVISION ``L$0``."""
        pid = self.program.program_id.upper()
        return {
            PREAMBLE if re.fullmatch(r"L\$\d+", s.name) else s.name
            for s in steps
            if s.statement == "Paragraph" and s.program.upper() == pid
        }

    @property
    def dead(self) -> list[str]:
        """Paragraphs that can never run, in source order."""
        return [p for p in self.paragraphs if p not in self.reachable]

    def never_runs(self, line: int) -> bool:
        """Whether the statement at ``line`` lies in a branch that never runs
        or a paragraph that is never reached."""
        if self._in_never_branch(line):
            return True
        para = next(
            (
                p.span.name
                for p in self.program.paragraphs
                if p.span.line_start <= line <= p.span.line_end
            ),
            None,
        )
        return para is not None and para not in self.reachable

    def _in_never_branch(self, line: int) -> bool:
        return any(b.lines[0] <= line <= b.lines[1] for b in self.never)

    @cached_property
    def never(self) -> list[Branch]:
        """IF branches and WHENs that constants alone rule out."""
        conditions = {}
        tree = dataflow.parser().parse(preprocess(self.source).text.encode())
        for node in dataflow.iter_nodes(tree.root_node):
            if node.type in ("if_header", "else_if_header", "when"):
                cond = node.child_by_field_name("condition") or next(
                    (c for c in node.children if c.type == "expr"), None
                )
                if cond is not None:
                    conditions[node.start_point[0] + 1] = cond
        out: list[Branch] = []

        def visit(stmts: list[Statement]) -> None:
            for i, stmt in enumerate(stmts):
                cond = conditions.get(stmt.ref.line_start)
                value = self._truth(cond) if cond is not None else None
                text = cond.text.decode(errors="replace") if cond is not None else ""
                if stmt.kind == "IF" and value is False and stmt.children:
                    out.append(Branch(stmt.ref.line_start, text, False, _span(stmt)))
                elif stmt.kind == "IF" and value is True:
                    nxt = stmts[i + 1] if i + 1 < len(stmts) else None
                    if nxt is not None and nxt.kind == "ELSE" and nxt.children:
                        out.append(Branch(stmt.ref.line_start, text, True, _span(nxt)))
                elif stmt.kind == "WHEN" and value is False and stmt.children:
                    out.append(Branch(stmt.ref.line_start, text, False, _span(stmt)))
                visit(stmt.children)

        for para in self.program.paragraphs:
            visit(para.statements)
        return out

    def _operand(self, node) -> tuple[str, object] | None:
        """A literal or constant field as ("num", Decimal) or ("str", text)."""
        text = node.text.decode(errors="replace").strip()
        if node.type == "qualified_word":
            const = self.constants.get(text.upper())
            item = self.items.get(text.upper())
            if const is None or item is None:
                return None
            numeric = item.pic is not None and item.pic.kind == "9"
            return _literal(const.value, numeric)
        if node.type in ("number", "string") or text.upper() in _FIGURATIVE:
            return _literal(text, None)
        return None

    def _truth(self, node) -> bool | None:
        """The value of a condition if constants alone decide it, else None."""
        kids = [c for c in node.children if c.type not in ("(", ")")]
        types = [c.type for c in kids]
        if node.type == "expr" and types in (["expr"],):
            return self._truth(kids[0])
        if len(kids) == 3 and kids[1].type in ("AND", "OR"):
            a, b = self._truth(kids[0]), self._truth(kids[2])
            if kids[1].type == "AND":
                return False if False in (a, b) else (None if None in (a, b) else True)
            return True if True in (a, b) else (None if None in (a, b) else False)
        if len(kids) == 2 and kids[0].type == "NOT":
            v = self._truth(kids[1])
            return None if v is None else not v
        if types in (["qualified_word"], ["qualified_word", "subref"]):
            # A subscripted condition name: every entry of a table no
            # statement writes holds the same VALUE.
            return self._condition_name(kids[0].text.decode(errors="replace"))
        if len(kids) == 3 and kids[1].type in _COMPARE:
            a, b = self._operand(kids[0]), self._operand(kids[2])
            if a is None or b is None or a[0] != b[0]:
                return None
            return _COMPARE[kids[1].type](a[1], b[1])
        return None

    def _condition_name(self, name: str) -> bool | None:
        """An 88-level name whose parent is a constant."""
        for item in self.items.values():
            values = item.conditions.get(name.upper())
            if values is None:
                continue
            const = self.constants.get(item.name.upper())
            decl = re.search(
                rf"^\s*88\s+{re.escape(name)}\b.*$",
                self.source,
                re.IGNORECASE | re.MULTILINE,
            )
            if const is None or decl is None:
                return None
            if re.search(r"\b(THRU|THROUGH)\b", decl[0], re.IGNORECASE):
                return None
            numeric = item.pic is not None and item.pic.kind == "9"
            have = _literal(const.value, numeric)
            return any(_literal(v, numeric) == have for v in values)
        return None

    # -- dependence -----------------------------------------------------

    @cached_property
    def _model(self):
        return slicer.build_model(self.program, self.include)

    def _storage(self, field: dataflow.Field) -> set[int]:
        """Fields sharing storage with ``field``: the groups holding it, its
        parts, anything that REDEFINES one of those, and anything one of those
        REDEFINES, each with its parts and the groups holding it."""
        symbols = [f for f in self._model.symbols.fields if not f.is_condition]

        def around(g: dataflow.Field) -> set[int]:
            return {id(f) for f in symbols if _inside(f, g) or _inside(g, f)}

        overlap = around(field) | {id(field)}
        changed = True
        while changed:
            changed = False
            names = {f.name.upper() for f in symbols if id(f) in overlap}
            redefined = {
                f.redefines.upper() for f in symbols if id(f) in overlap and f.redefines
            }
            for f in symbols:
                if id(f) in overlap:
                    continue
                up: dataflow.Field | None = f
                while up is not None and not (
                    up.redefines and up.redefines.upper() in names
                ):
                    up = up.parent
                if up is not None or f.name.upper() in redefined:
                    overlap |= around(f) | {id(f)}
                    changed = True
        return overlap

    def slice(self, output: str) -> tuple[set[int], list[slicer.Unit]]:
        """Field ids and statements the value of ``output`` depends on."""
        model = self._model
        targets = dataflow.resolve(output, model.symbols)
        if not targets:
            raise KeyError(f"{self.path.name} has no field {output}")
        by_id = {id(f): f for f in model.symbols.fields}
        caller_lines = {
            name: [s.ref.line_start for s in stmts]
            for name, stmts in self.callers.items()
        }
        worklist = {id(t) for t in targets}
        fields_seen: set[int] = set()
        included: dict[int, slicer.Unit] = {}
        paragraphs_seen: set[str] = set()

        def include(unit: slicer.Unit) -> None:
            if unit.line_start in included:
                return
            included[unit.line_start] = unit
            worklist.update(unit.use_ids | unit.cond_use_ids)
            for line in unit.guards:
                guard = model.by_line.get(line)
                if guard is not None:
                    include(guard)
            if unit.paragraph not in paragraphs_seen:
                paragraphs_seen.add(unit.paragraph)
                for line in caller_lines.get(unit.paragraph, []):
                    call = model.by_line.get(line)
                    if call is not None:
                        include(call)

        while worklist:
            v = worklist.pop()
            if v in fields_seen:
                continue
            related = self._storage(by_id[v]) if v in by_id else {v}
            fields_seen |= related
            for unit in model.units:
                if unit.def_ids & related:
                    include(unit)
        return fields_seen, sorted(included.values(), key=lambda u: u.line_start)

    def depends(self, output: str, on: str) -> bool:
        """Whether ``output`` can depend on the value of field ``on``."""
        fields_seen, _ = self.slice(output)
        targets = dataflow.resolve(on, self._model.symbols)
        if not targets:
            raise KeyError(f"{self.path.name} has no field {on}")
        return any(id(t) in fields_seen for t in targets)

    # -- constants and binding suggestions ------------------------------

    @cached_property
    def items(self) -> dict[str, Item]:
        return fields(self.source, self.include)

    @cached_property
    def constants(self) -> dict[str, Constant]:
        """Fields with a VALUE that no statement writes."""
        model = self._model
        written: set[int] = set()
        for unit in model.units:
            for v in unit.def_ids:
                f = next((g for g in model.symbols.fields if id(g) == v), None)
                written |= self._storage(f) if f is not None else {v}
        out: dict[str, Constant] = {}
        for f in model.symbols.fields:
            if f.is_condition or not f.has_value or id(f) in written:
                continue
            item = self.items.get(f.name.upper())
            if item is None or item.value is None or item.children:
                continue
            out[f.name.upper()] = Constant(
                f.name.upper(), item.value, item.line, item.file
            )
        return out

    @cached_property
    def _statements(self) -> list[tuple[str, int, str]]:
        """(verb, line, text) of every ACCEPT and DISPLAY, from the cleaned
        source with copybooks expanded, lines mapped to the original."""
        exp = expand(self.source, self.include)
        tree = dataflow.parser().parse(exp.text.encode())
        out = []
        for node in dataflow.iter_nodes(tree.root_node):
            if node.type in ("accept_statement", "display_statement"):
                file, line = dataflow.map_line(exp.line_map, node.start_point[0] + 1)
                if file:
                    continue
                out.append((node.type.split("_")[0].upper(), line, node))
        return sorted(out, key=lambda s: s[1])

    @cached_property
    def accepts(self) -> list[Site]:
        """Fields read by ACCEPT (not ACCEPT FROM DATE or the like), in order."""
        out = []
        for verb, line, node in self._statements:
            text = node.text.decode(errors="replace").upper()
            if verb != "ACCEPT" or re.search(r"\bFROM\b", text):
                continue
            refs = [r for r in map(dataflow.ref_of, node.children) if r is not None]
            out.extend(Site(r.name.upper(), line) for r in refs[:1])
        return out

    @cached_property
    def displays(self) -> list[Site]:
        """Fields printed by DISPLAY, each with the literal printed before it."""
        out = []
        for verb, line, node in self._statements:
            if verb != "DISPLAY":
                continue
            label = ""
            for child in node.children:
                text = child.text.decode(errors="replace")
                if child.type.endswith("literal") or text[:1] in "'\"":
                    label = text[1:-1] if text[:1] in "'\"" else text
                    continue
                ref = dataflow.ref_of(child)
                if ref is not None:
                    out.append(Site(ref.name.upper(), line, label))
                    label = ""
        return out


_FIGURATIVE = {"ZERO", "ZEROS", "ZEROES", "SPACE", "SPACES"}
_COMPARE = {
    "eq": lambda a, b: a == b,
    "ne": lambda a, b: a != b,
    "gt": lambda a, b: a > b,
    "lt": lambda a, b: a < b,
    "ge": lambda a, b: a >= b,
    "le": lambda a, b: a <= b,
}


def _literal(text: str, numeric: bool | None) -> tuple[str, object] | None:
    """A VALUE or literal as ("num", Decimal) or ("str", text without trailing
    spaces). ``numeric`` is the field's class, or None for a literal."""
    text = text.strip()
    upper = text.upper()
    if upper in ("ZERO", "ZEROS", "ZEROES"):
        return ("num", Decimal(0)) if numeric is not False else ("str", "0")
    if upper in ("SPACE", "SPACES"):
        return ("str", "")
    if text[:1] in "'\"":
        return ("str", text[1:-1].rstrip())
    try:
        number = Decimal(text)
    except InvalidOperation:
        return ("str", text.rstrip()) if numeric is False else None
    return ("num", number) if numeric is not False else ("str", text)


def _span(stmt: Statement) -> tuple[int, int]:
    first = stmt.children[0].ref.line_start
    last = max(s.ref.line_end for s in _walk(stmt.children))
    return first, last


def _inside(f: dataflow.Field, group: dataflow.Field) -> bool:
    """Whether ``f`` is ``group`` or lies inside it (by declaration chain)."""
    up: dataflow.Field | None = f
    while up is not None:
        if up is group:
            return True
        up = up.parent
    return False
