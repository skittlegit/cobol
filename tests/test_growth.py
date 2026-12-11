"""A17: the growth programs, their bindings and the scoring."""

from __future__ import annotations

import datetime as dt
import json

import pytest

from cobol_archaeologist import detect, growth, prove
from cobol_archaeologist.bind import Binding
from cobol_archaeologist.rules import rule


@pytest.mark.parametrize(("batch", "folder"), [("A17", "growth"), ("A19", "accounts")])
def test_every_program_has_a_binding_and_a_key_entry(batch, folder):
    out = growth.BATCHES[batch]
    key = json.loads((out / "key.json").read_text(encoding="utf-8"))
    programs = sorted(
        p.stem for p in (growth.ROOT / "data/programs" / folder).glob("*.cbl")
    )
    assert programs == sorted(p.stem for p in growth.bindings(batch))
    assert programs == sorted(key["programs"])
    for path in growth.bindings(batch):
        b = Binding.load(path, growth.ROOT)
        assert b.program.is_file()
        r = rule(b.rule)
        assert {line["input"] for line in b.accept} <= {v.name for v in r.inputs}
        assert set(b.display) <= set(r.outputs)


def _result(name, findings, classes=()):
    return {
        "program": f"data/programs/growth/{name}.cbl",
        "rule": "r",
        "findings": [{"class": c} for c in classes][:findings] or [{}] * 0,
        "depends_on_reading": {"runs": 0},
    }


def test_score_counts_found_classes_and_false_alarms():
    key = {
        "programs": {
            "A": {"defect": "D1"},
            "B": {"defect": "D5"},
            "C": {"defect": None},
        }
    }
    results = [
        _result("A", 1, ["D1"]),
        _result("B", 1, ["D1"]),
        _result("C", 0),
    ]
    s = growth.score(results, key)
    assert (s["defective"], s["found"], s["class_right"]) == (2, 2, 1)
    assert (s["conformant"], s["false_alarms"]) == (1, 0)
    assert "2 of 2 found" in growth.report(s)


# ------------------------------------------------------- A19: edge classes


def test_flip_finds_the_first_change():
    assert detect._flip(lambda k: k >= 17, 0, 100) == 17
    assert detect._flip(lambda k: True, 0, 100) is None


def test_whole_months_needs_the_same_n_from_every_start():
    starts = [dt.date(2027, 1, 31), dt.date(2027, 2, 17), dt.date(2027, 3, 19)]
    six = [(dt.date(2027, 7, 31) - starts[0]).days, 181, 184]
    assert detect._whole_months(starts, six) == 6
    assert detect._whole_months(starts, [120, 103, 104]) is None


def _finding(name: str) -> tuple[prove.Finding, prove.Target]:
    path = growth.bindings("A17")
    binding = Binding.load(next(p for p in path if p.stem == name), growth.ROOT)
    t = prove.target(binding, binding.program, [binding.program.parent])
    xs = [
        {
            "opened_date": dt.date(2027, 1, 28),
            "check_date": dt.date(2027, 1, 28) + dt.timedelta(days=d),
            "uploaded": False,
        }
        for d in range(1, 20)
    ]
    obs, _ = prove.observe(t.build, t.interface, t.rule, xs)
    f = prove.judge(t, obs).findings[0]
    return f, t


@pytest.mark.parametrize(("name", "cls"), [("CKYUPL2", "D1"), ("CKYUPL3", "D5")])
def test_edge_class_on_the_a17_programs(name, cls):
    # The A17 programs are the classifier's development set (post hoc).
    f, t = _finding(name)
    found = detect.edge_class(f, t, "overdue")
    assert found is not None and found[0] == cls, found
