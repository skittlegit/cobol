"""A17: the growth programs, their bindings and the scoring."""

from __future__ import annotations

import json

from cobol_archaeologist import growth
from cobol_archaeologist.bind import Binding
from cobol_archaeologist.rules import rule


def test_every_program_has_a_binding_and_a_key_entry():
    key = json.loads((growth.OUT / "key.json").read_text(encoding="utf-8"))
    programs = sorted(
        p.stem for p in (growth.ROOT / "data/programs/growth").glob("*.cbl")
    )
    assert programs == sorted(p.stem for p in growth.bindings())
    assert programs == sorted(key["programs"])
    for path in growth.bindings():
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
