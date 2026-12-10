"""A14: drift planted by the user, found blind."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from cobol_archaeologist import benchmark, cobc, planted, prove, recheck

needs_cobc = pytest.mark.skipif(shutil.which("cobc") is None, reason="cobc not on PATH")


@pytest.fixture(autouse=True)
def _cache(tmp_path, monkeypatch):
    monkeypatch.setattr(cobc, "CACHE_DIR", tmp_path / "cache")


def test_every_rule_of_a_kit_program_has_plain_words():
    rules = {benchmark.rule_of(c.program).id for c in recheck.cases()}
    assert rules <= set(planted.PLAIN)


def test_originals_are_the_a13_cases():
    assert planted.original_case("T6BO05").kind == "patched"
    assert planted.original_case("ACTIVAT1").kind == "base"
    assert planted.original_case("CBACT04C").kind == "base"  # after A13's freeze


def _kit(root: Path, name: str) -> Path:
    """A one-program kit, as ``kit`` writes it, without the session plumbing."""
    folder = root / "programs" / name
    folder.mkdir(parents=True)
    t = benchmark.target(planted.original_case(name), root / "work")
    for f in planted._sources(t):
        shutil.copy(f, folder / Path(f).name)
    (folder / "binding.json").write_text(json.dumps({"notes": "kit notes"}))
    (folder / "RULE.md").write_text("rule")
    return folder


@needs_cobc
def test_an_unchanged_copy_has_no_changes_and_runs_as_its_original(tmp_path):
    _kit(tmp_path, "LATEFEE2")
    assert planted.changes("LATEFEE2", tmp_path) == {}
    t = planted.target("LATEFEE2", tmp_path / "w", tmp_path)
    assert json.loads((tmp_path / "w" / "binding.json").read_text())["notes"] == (
        "kit notes"
    )
    xs = benchmark.swept(t)
    obs, _ = prove.observe(t.build, t.interface, t.rule, xs)
    assert obs and not prove.judge(t, obs).findings


@needs_cobc
def test_a_planted_threshold_is_a_change_and_a_violation(tmp_path):
    folder = _kit(tmp_path, "BOIDENT2")
    program = folder / "BOIDENT2.cbl"
    text = program.read_text()
    assert "10.00" in text
    program.write_text(text.replace("10.00", "15.00", 1))
    diff = planted.changes("BOIDENT2", tmp_path)
    assert list(diff) == ["BOIDENT2.cbl"] and any(
        "15.00" in d for d in diff["BOIDENT2.cbl"]
    )
    t = planted.target("BOIDENT2", tmp_path / "w", tmp_path)
    orig = benchmark.target(planted.original_case("BOIDENT2"), tmp_path / "o")
    assert planted.label(t, orig, [])["label"] == "violating"


def test_gates_count_false_alarms_on_clean_copies_and_recall_on_violating():
    rows = [
        {"program": "A", "label": "unchanged", "sweep+claude": False},
        {"program": "B", "label": "conformant change", "sweep+claude": True},
        {"program": "C", "label": "violating", "sweep+claude": True, "sweep": False},
        {"program": "D", "label": "violating", "sweep+claude": False},
        {"program": "E", "label": "depends on reading", "sweep+claude": True},
    ]
    g = planted.gates(rows)
    assert g["false alarms"] == {"programs": 2, "with findings": ["B"]}
    assert g["recall"]["violating"] == 2 and g["recall"]["found"] == 1
    assert g["pass"] == {
        "no finding on an unchanged or conformant copy": False,
        "recall": False,
    }
    assert g["reported"]["sweep alone"]["found"] == 0
