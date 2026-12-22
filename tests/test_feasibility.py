"""The A1 runner's helpers: applying mutants and drawing random inputs."""

from __future__ import annotations

import json

import pytest

from cobol_archaeologist import feasibility
from cobol_archaeologist.packs import load


def test_every_mutant_applies_to_exactly_one_place(tmp_path):
    for line in (feasibility.DATA / "mutants.jsonl").read_text().splitlines():
        mutant = json.loads(line)
        binding = json.loads(
            (
                feasibility.ROOT / "data" / "bindings" / f"{mutant['base']}.json"
            ).read_text()
        )
        base = feasibility.ROOT / binding["program"]
        work = tmp_path / mutant["id"]
        work.mkdir()
        program = feasibility._variant(base, mutant, work)
        changed = (work / mutant["file"]).read_text()
        original = (base.parent / mutant["file"]).read_text()
        assert changed != original
        assert len(changed.splitlines()) == len(original.splitlines())
        assert program.read_text() == (
            changed if mutant["file"] == base.name else base.read_text()
        )


def test_mutant_text_must_match_its_line(tmp_path):
    base = feasibility.SEED / "UNSOLIC1.cbl"
    bad = {
        "id": "X",
        "file": "UNSOLIC1.cbl",
        "line": 1,
        "before": "2 *",
        "after": "3 *",
    }
    with pytest.raises(ValueError):
        feasibility._variant(base, bad, tmp_path)


@pytest.mark.parametrize("rule", list(load().rules.values()), ids=list(load().rules))
def test_random_inputs_cover_every_input(rule):
    xs = feasibility.random_inputs(rule, 50, seed=1)
    assert len(xs) == 50
    assert all(set(x) == {v.name for v in rule.inputs} for x in xs)
    assert feasibility.random_inputs(rule, 50, seed=1) == xs
