"""The statement model behind dependence: each statement of a program with
the fields it writes (``def_ids``), reads (``use_ids``), tests in a condition
(``cond_use_ids``) and the statements that guard it.

Fields are ``dataflow.Field`` objects, identified by ``id()``. Def/use comes
from ``dataflow.classify`` on the syntax tree; guards come from the nesting of
``paragraphs.Statement``. The two are joined by original source line.
``static.Analysis.slice`` runs the dependence fixpoint over this model.
"""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field as dc_field
from pathlib import Path

from cobol_archaeologist import dataflow as _df
from cobol_archaeologist.cleaner import preprocess
from cobol_archaeologist.paragraphs import Program, Statement

_CONTAINER_KINDS = frozenset({"IF", "ELSE", "EVALUATE", "WHEN", "PERFORM_LOOP"})


@dataclass
class Unit:
    """One statement: the fields it writes and reads, and the lines of the
    IF, ELSE, EVALUATE, WHEN or inline PERFORM statements that guard it."""

    program: str
    paragraph: str
    line_start: int
    line_end: int
    kind: str
    def_ids: frozenset[int]
    use_ids: frozenset[int]
    cond_use_ids: frozenset[int]
    guards: tuple[int, ...]  # line_starts of guarding container units
    text: str
    is_container: bool
    target: str | None = None  # PERFORM_CALL / GOTO target paragraph


@dataclass
class Model:
    program: Program
    symbols: object
    units: list[Unit]
    by_line: dict[int, Unit] = dc_field(default_factory=dict)

    def __post_init__(self):
        for u in self.units:
            self.by_line.setdefault(u.line_start, u)


# --------------------------------------------------------------------------
# Building the per-program unit model
# --------------------------------------------------------------------------


def _resolve_ids(refs, symbols) -> frozenset[int]:
    ids: set[int] = set()
    for ref in refs:
        for target in _df.resolve_ref(ref, symbols):
            ids.add(id(target))
    return frozenset(ids)


def build_model(program: Program, search_paths: list[Path]) -> Model:
    symbols = _df.build_symbols(program, search_paths)
    program_path = Path(program.path)
    source = program_path.read_text(encoding="utf-8", errors="replace")
    tree = _df.parser().parse(preprocess(source).text.encode())
    proc = _df.procedure_division(tree.root_node)

    ast_defuse: dict[int, tuple[frozenset[int], frozenset[int]]] = {}
    ast_cond: dict[int, frozenset[int]] = {}
    if proc is not None:
        for node in _df.iter_nodes(proc):
            classified = _df.classify(node)
            if classified is not None:
                _kind, uses, defs = classified
                line = node.start_point[0] + 1
                u_ids = _resolve_ids(uses, symbols)
                d_ids = _resolve_ids(defs, symbols)
                if line in ast_defuse:
                    pu, pd = ast_defuse[line]
                    ast_defuse[line] = (pu | u_ids, pd | d_ids)
                else:
                    ast_defuse[line] = (u_ids, d_ids)
            cond = _df.condition_uses(node)
            if cond:
                # Key EVALUATE's subject by the evaluate_header line so it aligns
                # with the EVALUATE Statement; other hosts key by their own line.
                key_line = node.start_point[0] + 1
                if node.type == "evaluate_subject" and node.parent is not None:
                    key_line = node.parent.start_point[0] + 1
                ids = _resolve_ids(cond, symbols)
                ast_cond[key_line] = ast_cond.get(key_line, frozenset()) | ids

    units: list[Unit] = []

    def make_unit(stmt: Statement, guards: tuple[int, ...]) -> Unit:
        line = stmt.ref.line_start
        uses, defs = ast_defuse.get(line, (frozenset(), frozenset()))
        cond_ids = ast_cond.get(line, frozenset())
        para = stmt.ref.paragraph or _df.paragraph_of(program, line) or ""
        unit = Unit(
            program=program.program_id,
            paragraph=para,
            line_start=line,
            line_end=stmt.ref.line_end,
            kind=stmt.kind,
            def_ids=defs,
            use_ids=uses,
            cond_use_ids=cond_ids,
            guards=guards,
            text=_df.excerpt(program_path, line, stmt.ref.line_end),
            is_container=stmt.kind in _CONTAINER_KINDS,
            target=stmt.target,
        )
        units.append(unit)
        return unit

    def walk(stmts: list[Statement], guards: tuple[int, ...]) -> None:
        prev_if_line: int | None = None
        for stmt in stmts:
            unit = make_unit(stmt, guards)
            key = stmt.ref.line_start
            if stmt.kind == "IF":
                walk(stmt.children, guards + (key,))
                prev_if_line = key
            elif stmt.kind == "ELSE":
                # The parser makes ELSE a sibling of its IF, so the IF before
                # it is the ELSE's guard. ELSE IF chains nest as ELSE -> IF.
                paired = guards + ((prev_if_line,) if prev_if_line is not None else ())
                unit.guards = paired
                walk(stmt.children, paired)
            elif stmt.kind in ("EVALUATE", "WHEN", "PERFORM_LOOP"):
                walk(stmt.children, guards + (key,))

    for para in program.paragraphs:
        walk(para.statements, ())

    return Model(program=program, symbols=symbols, units=units)
