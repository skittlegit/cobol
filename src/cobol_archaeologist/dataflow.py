"""Fields and def/use for one program, from the tree-sitter syntax tree.

``build_symbols`` lists every data item with its level, parent chain, VALUE,
REDEFINES and declaration line (in its copybook when it comes from one).
``classify`` says which fields a statement writes and reads; ``condition_uses``
which fields a condition tests. ``resolve`` turns a name, qualified with
``OF``/``IN`` or not, into the fields it may mean: all of them when a bare name
is declared more than once. An 88-level name resolves to its parent field.

Not followed: subscripts and reference modification (``X(I:L)`` is ``X``).
A CALL may read and write every argument.
"""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field as dc_field
from functools import lru_cache
from pathlib import Path

from tree_sitter import Node, Parser

from cobol_archaeologist.copybooks import expand
from cobol_archaeologist.grammar import get_language
from cobol_archaeologist.paragraphs import Program
from cobol_archaeologist.refs import LineMapEntry, SourceRef

_COPYBOOK_EXTS = (".cpy", ".cbl")

# Condition/arithmetic-expression node types whose identifiers are all uses.
_CONDITION_HOSTS = ("if_header", "else_if_header", "when", "evaluate_subject")


# --------------------------------------------------------------------------
# Symbol table
# --------------------------------------------------------------------------


@dataclass
class Field:
    name: str
    level: int
    is_condition: bool  # 88-level condition name
    ancestors: tuple[str, ...]  # immediate parent first, up to the 01/77 record
    record: str
    parent: Field | None  # for 88: the field it qualifies; else structural parent
    decl_ref: SourceRef  # original-source declaration site
    decl_path: Path  # file the declaration lives in (for excerpt reading)
    has_value: bool
    redefines: str | None  # name of the field this one REDEFINES
    redefined_by: list[str] = dc_field(default_factory=list)


@dataclass
class ProgramSymbols:
    program_id: str
    program_path: Path
    fields: list[Field]

    def by_name(self, name: str) -> list[Field]:
        up = name.upper()
        return [f for f in self.fields if f.name.upper() == up]


def parser() -> Parser:
    p = Parser()
    p.set_language(get_language())
    return p


def map_line(line_map: list[LineMapEntry], expanded_line: int) -> tuple[str, int]:
    """(source_file, original_line) for an expanded-text line via the LineMap."""
    for entry in line_map:
        if entry.expanded_start <= expanded_line <= entry.expanded_end:
            return entry.source_file, entry.source_line_start + (
                expanded_line - entry.expanded_start
            )
    return "", expanded_line


def _child(node: Node, type_: str) -> Node | None:
    return next((c for c in node.children if c.type == type_), None)


def _entry_name(node: Node) -> str | None:
    en = _child(node, "entry_name")
    return en.text.decode(errors="replace").strip() if en else None


def build_symbols(program: Program, search_paths: list[Path]) -> ProgramSymbols:
    program_path = Path(program.path)
    source = program_path.read_text(encoding="utf-8", errors="replace")
    exp = expand(source, search_paths)
    tree = parser().parse(exp.text.encode())

    # Stem -> resolved path, for reading declaration excerpts from copybooks.
    file_paths: dict[str, Path] = {program.program_id.upper(): program_path}
    for base in search_paths:
        if base.is_dir():
            for entry in base.iterdir():
                if entry.is_file() and entry.suffix.lower() in _COPYBOOK_EXTS:
                    file_paths.setdefault(entry.stem.upper(), entry)

    descriptions: list[Node] = []

    def walk(n: Node) -> None:
        if n.type == "data_description":
            descriptions.append(n)
        for c in n.children:
            walk(c)

    walk(tree.root_node)

    fields: list[Field] = []
    by_name: dict[str, list[Field]] = {}
    stack: list[Field] = []  # structural ancestors (non-88), innermost last

    for node in descriptions:
        level_node = _child(node, "level_number")
        name = _entry_name(node)
        if level_node is None or name is None:
            continue
        try:
            level = int(level_node.text.decode().strip())
        except ValueError:
            continue

        expanded_line = node.start_point[0] + 1
        source_file, original_line = map_line(exp.line_map, expanded_line)
        # A declaration in a copybook is cited by the copybook's name and its
        # own line, one in the program by the program id.
        file_label = source_file.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
        stem = (
            Path(file_label).stem.upper() if file_label else program.program_id.upper()
        )
        decl_path = file_paths.get(stem, program_path)
        ref_program = stem if file_label else program.program_id

        end_line = original_line + (node.end_point[0] - node.start_point[0])
        redefines_node = _child(node, "redefines_clause")
        redefines = None
        if redefines_node is not None:
            qw = _first_qualified_word(redefines_node)
            if qw is not None:
                redefines = _words(qw)[0]

        is_88 = level == 88
        if not is_88:
            while stack and stack[-1].level >= level:
                stack.pop()
        parent = stack[-1] if stack else None
        ancestors = tuple(f.name for f in reversed(stack))
        record = ancestors[-1] if ancestors else name

        fld = Field(
            name=name,
            level=level,
            is_condition=is_88,
            ancestors=ancestors,
            record=record,
            parent=parent,
            decl_ref=SourceRef(
                program=ref_program, line_start=original_line, line_end=end_line
            ),
            decl_path=decl_path,
            has_value=_child(node, "value_clause") is not None,
            redefines=redefines,
        )
        fields.append(fld)
        by_name.setdefault(name.upper(), []).append(fld)
        if not is_88:
            stack.append(fld)

    # Back-fill REDEFINES reverse edges.
    for fld in fields:
        if fld.redefines:
            for target in by_name.get(fld.redefines.upper(), []):
                target.redefined_by.append(fld.name)

    return ProgramSymbols(
        program_id=program.program_id, program_path=program_path, fields=fields
    )


# --------------------------------------------------------------------------
# Reference extraction
# --------------------------------------------------------------------------


def _words(qualified_word: Node) -> list[str]:
    return [
        c.text.decode(errors="replace")
        for c in qualified_word.children
        if c.type == "WORD"
    ]


def _first_qualified_word(node: Node) -> Node | None:
    if node.type == "qualified_word":
        return node
    for c in node.children:
        found = _first_qualified_word(c)
        if found is not None:
            return found
    return None


@dataclass(frozen=True)
class Ref:
    name: str
    qualifiers: tuple[str, ...]
    node: Node


def ref_of(node: Node) -> Ref | None:
    """A single operand -> its base identifier reference (None for literals).

    The grammar emits a reference-modified/subscripted operand as SIBLING
    nodes — ``qualified_word`` (the base) followed by a standalone ``refmod``
    /``subref`` holding only the ``(start:len)``/``(index)`` expression. So a
    ``refmod``/``subref`` node contributes nothing (its index identifiers are
    not tracked — 'X(I:L) traces as X'); the base is captured from its sibling.
    ``arithmetic_x`` genuinely wraps its base, so it is unwrapped.
    """
    if node.type == "qualified_word":
        words = _words(node)
        if not words:
            return None
        return Ref(name=words[0], qualifiers=tuple(words[1:]), node=node)
    if node.type == "arithmetic_x":
        base = _first_qualified_word(node)
        return ref_of(base) if base is not None else None
    return None


def _refs_in(node: Node) -> list[Ref]:
    """Every identifier reference in an expression subtree. Subscript/refmod
    index expressions are skipped ('X(I:L) traces as X'); the base identifier
    is a sibling ``qualified_word`` and is captured on its own."""
    out: list[Ref] = []

    def walk(n: Node) -> None:
        if n.type == "qualified_word":
            r = ref_of(n)
            if r is not None:
                out.append(r)
            return
        if n.type in ("refmod", "subref"):
            return
        for c in n.children:
            walk(c)

    walk(node)
    return out


def _field_refs(node: Node, field_name: str) -> list[Ref]:
    return [
        r for r in map(ref_of, node.children_by_field_name(field_name)) if r is not None
    ]


# --------------------------------------------------------------------------
# Statement classification (normative table)
# --------------------------------------------------------------------------


def classify(node: Node) -> tuple[str, list[Ref], list[Ref]] | None:
    """(statement_kind, uses, defs) for a procedure statement, or None."""
    t = node.type
    if t == "move_statement":
        return "MOVE", _field_refs(node, "src"), _field_refs(node, "dst")
    if t == "compute_statement":
        right = node.child_by_field_name("right")
        defs = [
            ref_of(_first_qualified_word(c))
            for c in node.children_by_field_name("left")
        ]
        uses = _refs_in(right) if right is not None else []
        return "COMPUTE", uses, [d for d in defs if d is not None]
    # With GIVING only the GIVING (and REMAINDER) fields are written; without
    # it the receiving field is both read and written (ADD A TO B).
    if t == "add_statement":
        frm, to, giv = (
            _field_refs(node, "from"),
            _field_refs(node, "to"),
            _field_refs(node, "giving"),
        )
        return ("ADD", frm + to, giv) if giv else ("ADD", frm + to, to)
    if t == "subtract_statement":
        x, frm, giv = (
            _field_refs(node, "x"),
            _field_refs(node, "from"),
            _field_refs(node, "giving"),
        )
        return ("SUBTRACT", x + frm, giv) if giv else ("SUBTRACT", x + frm, frm)
    if t == "multiply_statement":
        v1, v2, giv = (
            _field_refs(node, "val1"),
            _field_refs(node, "val2"),
            _field_refs(node, "giving"),
        )
        return ("MULTIPLY", v1 + v2, giv) if giv else ("MULTIPLY", v1 + v2, v2)
    if t == "divide_statement":
        x, by, into = (
            _field_refs(node, "x"),
            _field_refs(node, "by"),
            _field_refs(node, "into"),
        )
        giv, rem = _field_refs(node, "giving"), _field_refs(node, "remainder")
        if giv:
            return "DIVIDE", x + by + into, giv + rem
        return "DIVIDE", x + into, into + rem
    if t == "initialize_statement":
        return "INITIALIZE", [], _field_refs(node, "x")
    if t == "accept_statement":
        return "ACCEPT", [], [r for r in map(ref_of, node.children) if r is not None]
    if t == "set_statement":
        uses, defs = [], []
        for sub in node.children:
            if sub.type in ("set_to", "set_up_down"):
                defs += (
                    _field_refs(sub, "from")
                    if sub.type == "set_to"
                    else _field_refs(sub, "x")
                )
                uses += _field_refs(sub, "to")
                if sub.type == "set_up_down":
                    uses += _field_refs(sub, "by") + _field_refs(sub, "x")
            elif sub.type == "set_to_true_false":
                defs += _field_refs(sub, "x")
        return "SET", uses, defs
    if t == "read_statement":
        return "READ", [], _field_refs(node, "into")
    if t == "string_statement":
        into = _field_refs(node, "into")
        targets = {r.node.id for r in into}
        return "STRING", [r for r in _refs_in(node) if r.node.id not in targets], into
    if t == "call_statement":
        # A called program may read and write every argument it is passed.
        refs = _refs_in(node)
        return "CALL", refs, refs
    if t == "unstring_statement":
        defs: list[Ref] = []
        for item in node.children:
            if item.type == "unstring_into_item":
                defs += _field_refs(item, "x")
        return "UNSTRING", [], defs
    if t == "write_statement":
        return "WRITE", _field_refs(node, "from"), []
    if t == "display_statement":
        return "DISPLAY", [r for r in map(ref_of, node.children) if r is not None], []
    return None


def condition_uses(node: Node) -> list[Ref]:
    if node.type == "if_header" or node.type == "else_if_header":
        cond = node.child_by_field_name("condition")
        return _refs_in(cond) if cond is not None else []
    if node.type == "when":
        return _refs_in(node)
    if node.type == "evaluate_subject":
        return _refs_in(node)
    if node.type == "perform_statement_loop":
        opt = node.child_by_field_name("option")
        if opt is None:
            return []
        # PERFORM ... UNTIL c, or PERFORM VARYING i ... UNTIL c (A7: the
        # loop bound was missed, so outputs seemed not to depend on it).
        hosts = [opt, *(c for c in opt.children if c.type == "perform_varying")]
        refs: list[Ref] = []
        for host in hosts:
            until = host.child_by_field_name("until")
            if until is not None:
                refs += _refs_in(until)
        return refs
    return []


# --------------------------------------------------------------------------
# Resolution + tracing
# --------------------------------------------------------------------------


@lru_cache(maxsize=64)
def _read_lines(path_str: str) -> list[str]:
    return Path(path_str).read_text(encoding="utf-8", errors="replace").splitlines()


def excerpt(path: Path, line_start: int, line_end: int) -> str:
    lines = _read_lines(str(path))
    chunk = lines[line_start - 1 : line_end]
    return "\n".join(s.rstrip() for s in chunk).strip()


def resolve(spec: str, symbols: ProgramSymbols) -> list[Field]:
    """Traced spec ('X' or 'X OF Y OF Z') -> candidate Fields in this program.
    An 88-level spec resolves to its parent field (use-of-parent semantics).

    COBOL names and the OF/IN qualifier keyword are case-insensitive, so the
    spec is upper-cased BEFORE splitting — splitting first would only match an
    already-uppercase " OF "/" IN " and silently return zero sites for
    `errmsgo of cosgn0ao` (review 2026-07-12, F5).
    """
    upper = spec.upper()
    parts = [p for p in upper.replace(" IN ", " OF ").split(" OF ") if p.strip()]
    primary = parts[0].strip()
    quals = [q.strip() for q in parts[1:]]
    cands = [f for f in symbols.fields if f.name.upper() == primary]
    if quals:
        cands = [
            f
            for f in cands
            if all(q in {a.upper() for a in f.ancestors} for q in quals)
        ]
    resolved: list[Field] = []
    for f in cands:
        target = f.parent if f.is_condition and f.parent is not None else f
        if target not in resolved:
            resolved.append(target)
    return resolved


def resolve_ref(ref: Ref, symbols: ProgramSymbols) -> list[Field]:
    spec = (
        ref.name
        if not ref.qualifiers
        else ref.name + " OF " + " OF ".join(ref.qualifiers)
    )
    return resolve(spec, symbols)


def procedure_division(root: Node) -> Node | None:
    if root.type == "procedure_division":
        return root
    for c in root.children:
        found = procedure_division(c)
        if found is not None:
            return found
    return None


def paragraph_of(program: Program, line: int) -> str | None:
    for para in program.paragraphs:
        if para.span.line_start <= line <= para.span.line_end:
            return para.span.name
    return None


def iter_nodes(root: Node):
    """Every node under ``root``, depth first, in source order."""
    stack = [root]
    while stack:
        n = stack.pop()
        yield n
        stack.extend(reversed(n.children))
