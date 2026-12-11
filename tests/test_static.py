"""Static analysis: reachability, dependence, constants, binding suggestions,
and agreement with GnuCOBOL traces."""

from __future__ import annotations

import json
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from cobol_archaeologist import cobc, dataflow, sweep
from cobol_archaeologist.bind import Binding, Interface
from cobol_archaeologist.corpus import Corpus
from cobol_archaeologist.feasibility import _variant
from cobol_archaeologist.rules import rule as get_rule
from cobol_archaeologist.static import Analysis, Site

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "static" / "STATIC.cbl"
PROGRAMS = ROOT / "data" / "programs"
SEED = PROGRAMS / "seed"
FEASIBILITY = ROOT / "data" / "feasibility"
ALL = sorted(p for d in ("seed", "temporal") for p in (PROGRAMS / d).glob("*.cbl"))
needs_cobc = pytest.mark.skipif(shutil.which("cobc") is None, reason="cobc not on PATH")


@pytest.fixture(scope="module")
def static():
    return Analysis(FIXTURE)


# -- the fixture ---------------------------------------------------------


def test_reachability(static):
    assert static.paragraphs == [
        "1000-MAIN",
        "2000-PENALTY",
        "2100-ROUND",
        "3000-NEVER",
        "4000-OLD-RULE",
    ]
    # 3000 follows the end of a PERFORM range, which returns; 4000 is
    # performed only when MODE-OLD, and WS-MODE is a constant 'A'.
    assert static.dead == ["3000-NEVER", "4000-OLD-RULE"]
    [branch] = static.never
    assert (branch.line, branch.condition, branch.value) == (28, "MODE-OLD", False)
    assert branch.lines == (29, 29)
    assert static.never_runs(29) and static.never_runs(44)
    assert not static.never_runs(26) and not static.never_runs(37)


def test_dependence(static):
    assert static.depends("WS-PENALTY", "WS-DAYS")
    assert static.depends("WS-PENALTY", "WS-LIMIT")
    # Through the IF that guards the PERFORM of the paragraph that sets it.
    assert static.depends("WS-PENALTY", "WS-WAIVED")
    assert not static.depends("WS-PENALTY", "WS-UNUSED")
    # A group MOVE carries its parts; a sibling part does not depend.
    assert static.depends("WS-COPY", "WS-DAYS")
    assert not static.depends("WS-NOTE", "WS-DAYS")
    lines = [u.line_start for u in static.slice("WS-PENALTY")[1]]
    assert {25, 26, 36, 37} <= set(lines)
    with pytest.raises(KeyError):
        static.depends("WS-NOTHING", "WS-DAYS")


def test_constants(static):
    found = {name: (c.value, c.line) for name, c in static.constants.items()}
    assert found["WS-LIMIT"] == ("7", 13)
    assert found["WS-MODE"] == ("A", 14)
    assert "WS-DAYS" not in found and "WS-UNUSED" not in found
    assert "WS-PENALTY" not in found and "WS-COPY" not in found


def test_binding_suggestions(static):
    assert static.accepts == [
        Site("WS-DAYS", 22),
        Site("WS-WAIVED", 23),
        Site("WS-UNUSED", 24),
    ]
    assert static.displays == [
        Site("WS-PENALTY", 32, "PENALTY: "),
        Site("WS-COPY", 33, "COPY: "),
    ]


def test_seed_d6_mutant_is_dead():
    """A1's D6 mutant M11 turns the run flag off; the penalty code is dead."""
    [m11] = [
        m
        for m in map(
            json.loads, (FEASIBILITY / "mutants.jsonl").read_text().splitlines()
        )
        if m["id"] == "M11"
    ]
    base = SEED / "CLSRUN7.cbl"
    assert Analysis(base).never == []
    with tempfile.TemporaryDirectory() as tmp:
        mutant = Analysis(_variant(base, m11, Path(tmp)), include=[SEED])
        [branch] = mutant.never
        assert (branch.condition, branch.value, branch.lines) == (
            "CLOSURE-PENALTY-ON",
            False,
            (16, 18),
        )


def test_bindings_match_suggestions():
    """Every binding reads and prints fields static analysis lists (a loop
    reads its fields more than once: compared as distinct fields, in order)."""
    for path in sorted((ROOT / "data" / "bindings").glob("*.json")):
        if not path.stem.isupper():
            continue
        binding = Binding.load(path)
        found = Analysis(binding.program)
        accepted = list(dict.fromkeys(s.field for s in found.accepts))
        bound = list(dict.fromkeys(line["field"].upper() for line in binding.accept))
        assert bound == accepted, path
        printed = {(s.label.strip(), s.field) for s in found.displays}
        for out in binding.display.values():
            assert (out["label"].strip(), out["field"].upper()) in printed, path


@pytest.mark.parametrize(
    ("name", "dead"),
    [
        ("DEADEX", ["DEAD-A", "DEAD-B"]),  # a PERFORM cycle nothing enters
        ("DEADISO", ["ISO-PARA"]),  # after a GOBACK, entered by nothing
        ("FALLTHRU", []),  # entered only by falling off MAIN-PARA
    ],
)
def test_dead_paragraphs(name, dead):
    assert Analysis(FIXTURE.parent / f"{name}.cbl").dead == dead


# -- CardDemo ------------------------------------------------------------

CARDDEMO = Corpus("carddemo")
needs_carddemo = pytest.mark.skipif(
    not CARDDEMO.available(), reason="CardDemo not fetched"
)


def _carddemo(name: str) -> Analysis:
    """A CardDemo program; online ones also take their screen maps' copybooks."""
    return Analysis(
        CARDDEMO.program(name), include=[*CARDDEMO.include, CARDDEMO.root / "cpy-bms"]
    )


@needs_carddemo
def test_slice_follows_performs_into_paragraphs():
    """TRAN-CAT-BAL is set two PERFORMs below CBTRN02C's opening paragraph;
    the slice holds both PERFORMs and the IF deciding between create and
    update."""
    found = _carddemo("CBTRN02C")
    units = found.slice("TRAN-CAT-BAL")[1]
    texts = " ".join(u.text for u in units)
    assert "PERFORM 2000-POST-TRANSACTION" in texts
    assert "PERFORM 2700-UPDATE-TCATBAL" in texts
    assert {u.paragraph for u in units} >= {
        "<preamble>",
        "2000-POST-TRANSACTION",
        "2700-UPDATE-TCATBAL",
    }
    assert found.depends("TRAN-CAT-BAL", "DALYTRAN-AMT")
    assert found.reachable == set(found.paragraphs)


@needs_carddemo
def test_slice_keeps_nested_and_evaluate_guards():
    reenter = _carddemo("COTRN02C").slice("CDEMO-PGM-REENTER")[1]
    assert {115, 120, 121} <= {u.line_start for u in reenter}
    flag = _carddemo("COSGN00C").slice("WS-ERR-FLG")[1]
    assert {"EVALUATE", "WHEN"} <= {u.kind for u in flag}


@needs_carddemo
def test_names_resolve_as_cobol_does():
    symbols = _carddemo("COSGN00C")._model.symbols
    [qualified] = dataflow.resolve("errmsgo in cosgn0ao", symbols)
    assert qualified.name == "ERRMSGO" and "COSGN0AO" in qualified.ancestors
    assert dataflow.resolve("ERR-FLG-ON", symbols) == dataflow.resolve(
        "WS-ERR-FLG", symbols
    )
    admin = _carddemo("COADM01C")._model.symbols
    [count] = dataflow.resolve("CDEMO-ADMIN-OPT-COUNT", admin)
    assert count.decl_ref.program == "COADM02Y" and count.has_value
    [curdate] = dataflow.resolve("WS-CURDATE", admin)
    assert "WS-CURDATE-N" in curdate.redefined_by


# -- agreement with traces ----------------------------------------------


def _disagreement(found: Analysis, run: cobc.Run) -> list[str]:
    """What a traced run reached that static analysis says cannot run. Only
    the analysed program's own steps count: a file may hold other programs."""
    pid = found.program.program_id.upper()
    own = found.path.name.upper()
    steps = [s for s in run.trace or () if s.program.upper() == pid]
    out = {f"paragraph {p}" for p in found.entered(steps) - found.reachable}
    out |= {
        f"line {s.line}"
        for s in steps
        if s.statement not in ("Paragraph", "Section", "Entry", "Exit")
        and s.file == own
        and found.never_runs(s.line)
    }
    return sorted(out)


@needs_cobc
def test_fixture_agrees_with_traces(static):
    build = cobc.compile_program(FIXTURE, trace=True)
    for lines in (["0010", "N", "1"], ["0003", "N", "0"], ["0010", "Y", "0"]):
        run = cobc.run(build, lines=lines)
        assert run.exit_code == 0 and not _disagreement(static, run)
    assert "3000-NEVER" not in run.paragraphs()


def _standalone(path: Path) -> bool:
    return "SELECT " not in path.read_text(errors="replace").upper()


@needs_cobc
@pytest.mark.parametrize("path", ALL, ids=[p.name for p in ALL])
def test_seed_programs_agree_with_traces(path):
    build = cobc.compile_program(path, trace=True, modules=cobc.callees(path))
    if not build.ok or not _standalone(path):
        pytest.skip("a module, or needs its files (CardDemo copies)")
    run = cobc.run(build, lines=[""] * 12)
    assert run.paragraphs(), "no trace"
    assert not _disagreement(Analysis(path), run)


def _sweep_agrees(name: str, mutant: dict | None) -> tuple[str, int, list[str]]:
    binding = Binding.load(ROOT / "data" / "bindings" / f"{name}.json")
    rule = get_rule(binding.rule, binding.effective)
    with tempfile.TemporaryDirectory() as tmp:
        program = _variant(binding.program, mutant, Path(tmp))
        include = [Path(tmp), SEED]
        source = program.read_text(encoding="utf-8")
        interface = Interface(binding, source, include)
        build = cobc.compile_program(program, include=include, trace=True)
        found = Analysis(program, include=[SEED])
        problems: set[str] = set()
        runs = 0
        for x in sweep.inputs(rule, source, binding.bound_inputs()):
            try:
                lines = interface.lines({**binding.assumed(rule), **x})
            except ValueError:
                continue
            problems |= set(_disagreement(found, cobc.run(build, lines=lines)))
            runs += 1
    return (mutant or {}).get("id", name), runs, sorted(problems)


@needs_cobc
def test_sweeps_agree_with_traces():
    """Every paragraph and statement the sweep reaches, on every A1 base and
    mutant, is statically reachable."""
    mutants = [
        json.loads(line)
        for line in (FEASIBILITY / "mutants.jsonl").read_text().splitlines()
    ]
    cases = [  # corpus programs: test_carddemo_agrees_with_traces
        (p.stem, None)
        for p in sorted((ROOT / "data" / "bindings").glob("*.json"))
        if p.stem.isupper() and Binding.load(p).corpus is None
    ]
    cases += [(m["base"], m) for m in mutants]
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda c: _sweep_agrees(*c), cases))
    assert sum(runs for _, runs, _ in results) > 10_000
    assert [(case, p) for case, _, p in results if p] == []


@needs_cobc
def test_carddemo_agrees_with_traces():
    corpus = CARDDEMO
    if not corpus.available():
        pytest.skip("CardDemo not fetched")
    include = corpus.include
    checked = 0
    for name, spec in corpus.spec["batch"].items():
        if "expect" in spec:
            continue
        outcome = corpus.run(name, trace=True)
        found = Analysis(corpus.program(name), include=include)
        assert outcome.run.paragraphs(), name
        assert not _disagreement(found, outcome.run), name
        checked += 1
    assert checked == 7


def test_a_loop_bound_is_a_dependence():
    # PERFORM VARYING ... UNTIL i > n: the outputs depend on n (A7).
    a = Analysis(SEED / "T6CL02.cbl")
    assert a.depends("WS-PENALTY-AMT", "WS-ELAPSED-DAYS")
    assert Analysis(SEED / "CLOSPEN6.cbl").depends("WS-TOT-PENALTY", "WS-REQ-COUNT")


def test_a_subscripted_condition_name_on_a_constant_table():
    # Every BUSINESS-DAY flag keeps its VALUE 'N': the count never moves (A7).
    a = Analysis(SEED / "T6CL05.cbl")
    assert [(b.line, b.value) for b in a.never] == [(25, False)]
    assert a.never_runs(26)


def test_a_redefines_reads_the_storage_it_redefines():
    # WS-AO-NUM REDEFINES WS-AM-OUT, whose parts are computed from the
    # opening date: the status depends on it (A19, post hoc).
    a = Analysis(PROGRAMS / "accounts" / "SMLPER3.cbl")
    assert a.depends("WS-AO-NUM", "WS-AO-YY")
    assert a.depends("WS-OPERATIONAL", "WS-OPEN-DATE")
