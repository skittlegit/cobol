"""Scoring what intake makes of the RBI Directions against the RBI pack."""

from __future__ import annotations

import json

import pytest

from cobol_archaeologist import intake, intake_eval, packs

CAP = """from decimal import Decimal

from rulekit import Rule, Var, exactly


def required(x):
    if x["already"] + x["new"] > Decimal(200000):
        return {"taken": exactly(False)}
    return {}


VERSIONS = [
    Rule(
        id="yearly-credits",
        record="25#4",
        cite="para 25(4)",
        effective="2025-11-28",
        inputs=(Var("already", "amount"), Var("new", "amount")),
        outputs=("taken",),
        readings={"over the cap": required},
        probes=lambda: [
            {"already": Decimal(200000 + d), "new": Decimal(1)} for d in range(-3, 3)
        ],
    )
]
"""
ADAPTERS = [
    {
        "rule": "yearly-credits",
        "x": lambda x: {"already": x["fy_credits"], "new": x["credit"]},
        "y": lambda x, y: {"taken": y["accepted"]},
    }
]


@pytest.fixture
def build(tmp_path):
    def make(a=CAP, b=CAP):
        folder = tmp_path / "kyc"
        (folder / "rules" / "yearly-credits").mkdir(parents=True)
        for side, code in (("a", a), ("b", b)):
            path = folder / "rules" / "yearly-credits" / f"{side}.py"
            path.write_text(code, encoding="utf-8")
        amount = {"kind": "amount", "meaning": "Credits."}
        for name, data in {
            "pack.json": {
                "id": "kyc",
                "title": "KYC",
                "anchor": "2025-11-28",
                "documents": {},
                "rules": ["yearly-credits"],
            },
            "interface.json": {
                "yearly-credits": {
                    "clauses": ["25#4"],
                    "paragraphs": ["25"],
                    "inputs": {"already": amount, "new": amount},
                    "outputs": {"taken": {"kind": "bool", "meaning": "Accepted."}},
                }
            },
        }.items():
            packs._write(folder / name, data)
        return packs.load(folder)

    return make


def _score(pack):
    return intake_eval.score_rule(pack, "otp-credit-cap", ADAPTERS)


def test_every_record_has_its_paragraph():
    found = {**intake_eval.records("cards"), **intake_eval.records("kyc")}
    assert len(found) == 30
    assert found["KYC-otp-credits"]["paragraph"] == "25"
    [text] = found["KYC-otp-credits"]["texts"]
    assert "aggregate of all credits" in text  # its own item, not the lead-in


def test_the_same_rule_in_other_names_is_right(build):
    row = _score(build())
    assert row["points"] > 100 and row["not expressible"] == 0
    assert row["differs"] == {"a": 0, "b": 0} and not row["flagged"]


def test_an_error_in_one_encoding_is_flagged(build):
    row = _score(build(b=CAP.replace("> Decimal", ">= Decimal")))
    assert row["differs"]["a"] == 0 < row["differs"]["b"]
    assert row["flagged"] and row["stricter than every reading of ours"] == 0


def test_an_error_both_make_is_not_flagged_but_is_counted(build):
    wrong = CAP.replace("200000", "150000")
    row = _score(build(wrong, wrong))
    assert not row["flagged"] and min(row["differs"].values()) > 0
    assert row["stricter than every reading of ours"] > 0


def test_adapters_are_checked_on_our_probes(build, tmp_path):
    pack = build()
    head = "ADAPTERS = {'otp-credit-cap': [{'rule': 'yearly-credits', "
    good = "'x': lambda x: {'already': x['fy_credits'], 'new': x['credit']}, "
    tail = "'y': lambda x, y: {'taken': y['accepted']}}]}"
    for code, said in (
        (head + good + tail, None),
        (head + "'x': lambda x: {'already': 1}, " + tail, "names ['already']"),
        (head + good.replace("x['credit']", "3") + tail, "new is not amount"),
        ("ADAPTERS = {}", "no entry for otp-credit-cap"),
    ):
        (tmp_path / "adapters.py").write_text(code, encoding="utf-8")
        problems = intake_eval.check_adapters(pack, ["otp-credit-cap"], tmp_path)
        assert (problems == []) if said is None else (said in problems[0])


def test_adapters_are_written_before_any_encoding(build, tmp_path):
    pack = build()
    drafted = packs.replace(pack, versions={})
    row = {"id": "25#4", "paragraph": "25", "item": "", "verdict": "checkable"}
    text = intake_eval.records("kyc")["KYC-otp-credits"]["texts"][0]
    (pack.folder / "sorted.jsonl").write_text(json.dumps({**row, "quote": text}))
    packs._jsonl.cache_clear()
    folder, _ = intake_eval.adapt(drafted, "kyc", False, tmp_path / "w")
    assert {p.name for p in folder.iterdir()} == {"TASK.md", "ours.json", "theirs.json"}


def test_only_clauses_that_cover_a_record_are_selected(build):
    pack = build()
    row = {"item": "", "reason": "x"}
    text = intake_eval.records("kyc")["KYC-otp-credits"]["texts"][0]
    rows = [
        {**row, "id": "25#4", "paragraph": "25", "verdict": "checkable"},
        {**row, "id": "25#5", "paragraph": "25", "verdict": "unsure"},
        {**row, "id": "26#1", "paragraph": "26", "verdict": "checkable"},
    ]
    path = pack.folder / "sorted.jsonl"
    path.write_text(
        "\n".join(json.dumps({**r, "quote": text}) for r in rows), encoding="utf-8"
    )
    packs._jsonl.cache_clear()
    assert intake_eval.selected(pack, "kyc") == ["25#4"]
    assert intake_eval.our_rules(pack, "kyc") == ["otp-credit-cap"]
    assert intake.clauses(pack)[1]["verdict"] == "unsure"
