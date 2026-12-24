"""A regulator's worked examples as test cases for a pack's rules."""

from __future__ import annotations

import pytest
from test_intake import DRAFTED, RULE, _encoded, pack  # noqa: F401

from cobol_archaeologist import answer_key, packs

EXAMPLES = [
    {
        "id": "EX-1",
        "facts": "No parent has signed. The bank grants a limit of $1,600.",
        "outcome": "The limit is not permitted because it exceeds $1,500.",
    },
    {"id": "EX-2", "facts": "A letter.", "outcome": "The letter must be polite."},
]
CASE = {
    "rule": "credit-limit",
    "inputs": {"guarantor": False},
    "outputs": {"limit": "1600"},
    "says": "breaks",
    "because": "The limit is not permitted",
}


def _cases(*cases):
    return {"EX-1": {"cases": list(cases)}, "EX-2": {"skip": "wording"}}


@pytest.mark.parametrize(
    ("change", "said"),
    [
        ({}, None),
        ({"because": "The limit is permitted"}, "word for word"),
        ({"rule": "other"}, "no rule 'other'"),
        ({"inputs": {}}, "inputs must be exactly"),
        ({"outputs": {"limit": "lots"}}, "InvalidOperation"),
        ({"says": "maybe"}, "says 'maybe'"),
    ],
)
def test_cases_are_checked(tmp_path, change, said):
    packs._write(tmp_path / "cases.json", _cases({**CASE, **change}))
    problems = answer_key.check_cases(DRAFTED, EXAMPLES, tmp_path)
    assert problems == [] if said is None else said in problems[0]


def test_no_example_can_be_dropped(tmp_path):
    packs._write(tmp_path / "cases.json", {"EX-1": {"cases": [CASE]}})
    assert answer_key.check_cases(DRAFTED, EXAMPLES, tmp_path) == ["EX-2 is missing"]


def test_a_wrong_encoding_fails_the_key(pack, tmp_path):  # noqa: F811
    loose = RULE.replace("Decimal(1500)", "Decimal(1800)")
    p = _encoded(pack, tmp_path, loose)

    def session(folder):
        names = {f.name for f in folder.iterdir()}
        assert not {"rules", "gaps.json"} & names  # it sees no encoding
        packs._write(
            folder / "cases.json",
            _cases(CASE, {**CASE, "outputs": {"limit": "1500"}, "says": "allowed"}),
        )
        return answer_key.intake.Session(folder, 0.1, [])

    answer_key.write(p, EXAMPLES, True, tmp_path / "key", session)
    result = answer_key.score(p)
    assert result["cases"] == 2 and result["examples used"] == 1
    assert result["right"] == {"a": 2, "b": 1, "standing": 1}
    assert result["wrong"][0]["rule"] == "credit-limit"
    assert result["encodings differ on"] == ["credit-limit"]
    assert result["wrong"][0]["b"] == "allowed"


def test_the_committed_rules_pass_every_worked_example(monkeypatch):
    """Since A25. Comparing the encodings is slow and is not needed here."""
    monkeypatch.setattr(answer_key.intake, "disagreements", lambda *a: [])
    regz = packs.load("regz")
    found = answer_key.score(regz)
    assert found["wrong"] == []
    assert found["right"] == packs._json(regz.folder / "score.json")["right"]
