"""Regulation packs: loading, approval, and what a rule file may contain."""

from __future__ import annotations

import json
import shutil
from concurrent.futures import ThreadPoolExecutor

import pytest

from cobol_archaeologist import packs

RULE = """from rulekit import Rule, Var, at_most

VERSIONS = [
    Rule(
        id="fee-cap",
        record="A-1",
        cite="A, para 1",
        effective="2020-01-01",
        inputs=(Var("limit", "int"),),
        outputs=("fee",),
        readings={"a tenth": lambda x: {"fee": at_most(x["limit"] // 10)}},
        probes=lambda: [{"limit": 100}],
    )
]
"""


@pytest.fixture
def pack(tmp_path):
    folder = tmp_path / "a"
    (folder / "rules").mkdir(parents=True)
    (folder / "text").mkdir()
    (folder / "rules" / "fee-cap.py").write_text(RULE, encoding="utf-8")
    for name, data in {
        "pack.json": {
            "id": "a",
            "title": "A",
            "anchor": "2025-01-01",
            "documents": {"one": {"text": "one", "about": "Document one"}},
            "rules": ["fee-cap"],
        },
        "interface.json": {
            "fee-cap": {
                "inputs": {"limit": "The credit limit."},
                "outputs": {"fee": ["int", "The fee charged."]},
            }
        },
        "excerpts.json": {"fee-cap": [{"doc": "one", "chunk": "one::1"}]},
    }.items():
        (folder / name).write_text(json.dumps(data), encoding="utf-8")
    (folder / "text" / "one.jsonl").write_text(
        json.dumps({"chunk_id": "one::1", "text": "No fee above a tenth."}) + "\n",
        encoding="utf-8",
    )
    return folder


def _fresh(folder):
    packs.load.cache_clear()
    packs._jsonl.cache_clear()
    return packs.load(folder)


def test_a_rule_nobody_approved_proves_nothing(pack):
    p = _fresh(pack)
    assert p.needs_approval and p.approved_by("fee-cap") is None
    assert p.rule("fee-cap").source == "unapproved"
    assert p.rule("fee-cap").breaks_every_reading({"limit": 100}, {"fee": 11})


def test_an_approval_makes_a_rule_count(pack):
    _fresh(pack).approve("fee-cap", "A. Person", "2026-12-22")
    p = _fresh(pack)
    assert p.approved_by("fee-cap") == "A. Person, 2026-12-22"
    assert p.rule("fee-cap").source == "primary"
    with pytest.raises(ValueError, match="needs a name"):
        p.approve("fee-cap", " ")


@pytest.mark.parametrize(
    ("file", "old", "new"),
    [
        ("rules/fee-cap.py", "// 10", "// 5"),
        ("interface.json", "The fee charged.", "Any fee."),
        ("text/one.jsonl", "a tenth", "a fifth"),
    ],
)
def test_a_change_voids_the_approval(pack, file, old, new):
    _fresh(pack).approve("fee-cap", "A. Person")
    path = pack / file
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")
    p = _fresh(pack)
    assert p.approved_by("fee-cap") is None
    assert p.rule("fee-cap").source == "unapproved"


def test_a_pack_cannot_drop_approval_without_saying_why(pack):
    about = json.loads((pack / "pack.json").read_text(encoding="utf-8"))
    for approval, needed in (
        ({"required": False}, True),
        ({"required": False, "why": "older than approvals"}, False),
        ({}, True),
    ):
        about["approval"] = approval
        (pack / "pack.json").write_text(json.dumps(about), encoding="utf-8")
        assert _fresh(pack).needs_approval is needed


@pytest.mark.parametrize(
    "line",
    [
        "import os",
        "from pathlib import Path",
        "from . import x",
        "open('x')",
        "eval('1')",
        "().__class__",
        "__import__('os')",
        "getattr(dec, 'x')",
    ],
)
def test_a_rule_file_only_computes(line):
    with pytest.raises(ValueError, match="not allowed"):
        packs.check_source(f"from rulekit import dec\n{line}\n", "x.py")


def test_threads_can_load_a_pack_side_by_side():
    def fresh(_):
        return len(packs.load.__wrapped__("rbi").versions)

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert set(pool.map(fresh, range(16))) == {29}


def test_loading_a_pack_refuses_such_a_file(pack):
    (pack / "rules" / "common.py").write_text("import os\n", encoding="utf-8")
    with pytest.raises(ValueError, match="common.py:1: import os"):
        _fresh(pack)


def test_a_rule_file_holds_only_its_own_rule(pack):
    shutil.copy(pack / "rules" / "fee-cap.py", pack / "rules" / "other.py")
    about = json.loads((pack / "pack.json").read_text(encoding="utf-8"))
    about["rules"] = ["other"]
    (pack / "pack.json").write_text(json.dumps(about), encoding="utf-8")
    with pytest.raises(ValueError, match="other.py holds"):
        _fresh(pack)


def test_a_missing_pack_is_named():
    with pytest.raises(FileNotFoundError, match="no regulation pack nowhere"):
        packs.find("nowhere")


def test_the_rbi_pack():
    p = packs.load("rbi")
    assert len(p.versions) == 29
    assert sum(len(v) for v in p.versions.values()) == 58
    assert not p.needs_approval and "nobody has signed" in packs._show(p)[2]
    assert set(p.interface) == set(p.excerpts) == set(p.versions)
    files = {f.stem for f in (p.folder / "rules").glob("*.py")} - {"common"}
    assert files == set(p.versions)
    records = {r["record_id"] for r in p.clauses()}
    encoded = {v.record for vs in p.versions.values() for v in vs}
    assert records == encoded | set(p.about["not_executable"])
    with pytest.raises(LookupError):
        p.rule("low-risk-grace", "2020-01-01")


def test_the_rulebook_text_holds_every_rule():
    text = packs.rulebook("rbi")
    for rule_id in packs.load("rbi").versions:
        assert f"# ===== {rule_id}.py" in text
