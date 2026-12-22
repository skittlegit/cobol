"""From a document to a pack: splitting, checks on what sessions return, the
two encodings, review and approval. The sessions here are scripted."""

from __future__ import annotations

import datetime as dt
import json
import re
from decimal import Decimal
from pathlib import Path

import pytest

from cobol_archaeologist import intake, packs

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "tests" / "fixtures" / "intake" / "policy.txt"
RULE = """from decimal import Decimal

from rulekit import Rule, Var, at_most


def cap(x):
    return Decimal(2500) if x["guarantor"] else Decimal(1500)


VERSIONS = [
    Rule(
        id="credit-limit",
        record="3#1",
        cite="para 3(a)",
        effective="2026-01-01",
        inputs=(Var("guarantor", "bool"),),
        outputs=("limit",),
        readings={"the limit is allowed": lambda x: {"limit": at_most(cap(x))}},
        probes=lambda: [{"guarantor": g} for g in (True, False)] * 3,
    )
]
"""
DRAFTED = {
    "credit-limit": {
        "clauses": ["3#1"],
        "paragraphs": ["2", "3"],
        "inputs": {"guarantor": {"kind": "bool", "meaning": "A parent signed."}},
        "outputs": {"limit": {"kind": "amount", "meaning": "The limit granted."}},
    }
}


@pytest.fixture
def pack(tmp_path):
    folder = tmp_path / "norvale"
    assert intake.new(folder, POLICY, "Norvale student cards", "2026-01-01") == 10
    return packs.load(folder)


class Sessions:
    """Stands in for Claude: ``write`` does what a session would."""

    def __init__(self, write):
        self.write, self.folders = write, []

    def __call__(self, folder):
        self.folders.append(folder)
        n = sum(f == folder for f in self.folders)
        self.write(folder, n)
        (folder / f"transcript{n}.jsonl").write_text("{}\n", encoding="utf-8")
        return intake.Session(folder, 0.5, [])


def _sorter(folder, _n):
    rows = []
    for part in (folder / "document.md").read_text(encoding="utf-8").split("## ")[1:]:
        name, text = part.split("\n\n", 1)
        verdict = "checkable" if name in ("3", "4", "5") else "not checkable"
        rows.append(
            {
                "paragraph": name,
                "item": "",
                "verdict": verdict,
                "quote": text.strip(),
                "reason": "x",
            }
        )
    intake._lines(folder / "clauses.jsonl", rows)


def _drafter(folder, _n):
    given = json.loads((folder / "clauses.json").read_text(encoding="utf-8"))
    packs._write(folder / "interface.json", DRAFTED)
    packs._write(folder / "left_out.json", {c: "no rule" for c in given if c != "3#1"})


def _encoder(second=RULE):
    def write(folder, _n):
        code = second if "encode-b" in folder.name else RULE
        (folder / "rules" / "credit-limit.py").write_text(code, encoding="utf-8")
        packs._write(folder / "gaps.json", {"credit-limit": []})

    return write


def _encoded(pack, tmp_path, second=RULE):
    for step, write in (
        (intake.sort, _sorter),
        (intake.draft, _drafter),
        (intake.encode, _encoder(second)),
    ):
        step(
            packs.load(pack.folder),
            True,
            work_dir=tmp_path / step.__name__,
            run=Sessions(write),
        )
    return packs.load(pack.folder)


# ----------------------------------------------------------------- splitting


def test_paragraphs_follow_the_numbers(pack):
    rows = {r["clause_id"]: r["text"] for r in pack.text("policy")}
    assert list(rows) == ["front", *"123456", "annex-a", "annex-a:1", "annex-a:2"]
    assert rows["6"] == "The Board shall review this policy every year."
    assert "(b) Branch staff" in rows["3"]  # a list inside does not split it
    assert "...." not in rows["front"]


def test_page_numbers_and_repeated_headers_go():
    texts = [f"Draft policy\n{n}. Clause {n} says so.\n{n}" for n in range(1, 6)]
    rows = intake.split(texts)
    assert [(r["clause_id"], r["text"], r["page_start"]) for r in rows] == [
        (str(n), f"Clause {n} says so.", n) for n in range(1, 6)
    ]


def test_a_document_without_numbers_splits_at_blank_lines():
    rows = intake.split(["One rule.\n\nAnother rule.\n\nA third."])
    assert [r["text"] for r in rows] == ["One rule.", "Another rule.", "A third."]


def test_a_split_document_is_taken_as_it_is(tmp_path):
    path = tmp_path / "reg.jsonl"
    row = {"clause_id": "1026.53(a)", "text": "General  rule."}
    path.write_text(json.dumps(row) + "\n", encoding="utf-8")
    assert intake.paragraphs(path) == [{**row, "text": "General rule."}]
    path.write_text((json.dumps(row) + "\n") * 2, encoding="utf-8")
    with pytest.raises(ValueError, match="share a clause_id"):
        intake.paragraphs(path)


def test_the_rbi_directions_split_at_every_paragraph():
    pytest.importorskip("pypdf")
    sources = packs.PACKS / "rbi" / "sources"
    for name, last, known in (
        ("cc-dc-directions-2025.pdf", 90, ("cc2025", "19", "19")),
        ("kyc-directions-2025.pdf", 60, ("kyc2025", "67", "67")),
    ):
        rows = {r["clause_id"]: r for r in intake.paragraphs(sources / name)}
        assert [str(n) for n in range(1, last + 1) if str(n) not in rows] == []
        document, chunk, paragraph = known
        [ours] = [
            c for c in packs.load("rbi").text(document) if c["clause_id"] == chunk
        ]
        words = intake._norm(ours["text"]).removeprefix(f"{chunk}.")[:200]
        assert words in intake._norm(rows[paragraph]["text"])


# ------------------------------------------------------------------ sessions


def test_nothing_is_sent_without_asking(pack, tmp_path, capsys):
    run = Sessions(_sorter)
    folders, cost = intake.sort(pack, False, work_dir=tmp_path / "w", run=run)
    assert not run.folders and cost == 0
    assert (folders[0] / "TASK.md").exists()
    assert intake.main(["sort", str(pack.folder), "--work", str(tmp_path / "v")]) == 1
    assert "nothing sent" in capsys.readouterr().out


def test_the_session_has_no_web_and_no_shell(monkeypatch):
    monkeypatch.setattr(intake.shutil, "which", lambda _: "claude")
    words = intake.command()
    assert words[words.index("--tools") + 1] == "Read,Write,Edit,Glob,Grep"
    assert "--restricted" in words and "--strict-mcp-config" in words
    assert "opus" in words[words.index("--model") + 1]


def test_a_path_outside_the_folder_is_seen(tmp_path):
    inside = [str(tmp_path / "a.md"), "rules/x.py", "."]
    assert intake.outside(inside, tmp_path) == []
    away = ["../secret.md", str(tmp_path.parent / "b.md"), "C:/other/x"]
    assert intake.outside(away, tmp_path) == away
    message = {
        "type": "assistant",
        "message": {
            "content": [{"type": "tool_use", "input": {"file_path": "../secret.md"}}]
        },
    }
    assert intake.touched(json.dumps(message)) == ["../secret.md"]


def test_a_session_may_open_its_own_long_output(tmp_path):
    def saved(folder):
        slug = re.sub(r"[^A-Za-z0-9]", "-", str(folder.resolve()))
        return f"C:/Users/x/.claude/projects/{slug}/ab-12/tool-results/toolu_1.txt"

    assert intake.outside([saved(tmp_path)], tmp_path) == []
    others = [
        saved(tmp_path.parent),
        saved(tmp_path).replace("tool-results", "memory"),
        saved(tmp_path).replace("toolu_1.txt", "../../../other/tool-results/x.txt"),
    ]
    assert intake.outside(others, tmp_path) == others


def test_a_failed_check_goes_back_once(pack, tmp_path):
    def careless(folder, n):
        _sorter(folder, n)
        path = folder / "clauses.jsonl"
        if n == 1:
            text = path.read_text(encoding="utf-8")
            path.write_text(text.replace("The Board", "The Bored"), encoding="utf-8")
        else:
            assert "not in paragraph 6" in (folder / "TASK.md").read_text("utf-8")

    run = Sessions(careless)
    _, cost = intake.sort(pack, True, work_dir=tmp_path / "w", run=run)
    assert len(run.folders) == 2 and cost == 1.0

    with pytest.raises(RuntimeError, match="problems left"):
        intake.sort(
            pack,
            True,
            work_dir=tmp_path / "x",
            run=Sessions(lambda folder, n: careless(folder, 1)),
        )


def test_every_paragraph_must_be_sorted(pack, tmp_path):
    rows = pack.text("policy")
    (tmp_path / "clauses.jsonl").write_text(
        json.dumps(
            {
                "paragraph": "6",
                "item": "",
                "verdict": "maybe",
                "quote": "The Board shall review",
                "reason": "x",
            }
        ),
        encoding="utf-8",
    )
    problems = intake.check_sorted(rows, tmp_path)
    assert "clauses.jsonl entry 1: verdict 'maybe'" in problems
    assert "paragraph 5 has no line" in problems


def test_a_draft_must_use_every_clause_and_name_kinds(tmp_path):
    entry = json.loads(json.dumps(DRAFTED["credit-limit"]))
    entry["paragraphs"].append("99")
    entry["inputs"]["guarantor"]["kind"] = "text"
    packs._write(tmp_path / "interface.json", {"Credit Limit": entry})
    problems = intake.check_draft({"3#1", "4#1"}, {"2", "3"}, tmp_path)
    for said in ("lower-case id", "no paragraph '99'", "needs a kind", "clause 4#1"):
        assert any(said in p for p in problems), said


@pytest.mark.parametrize(
    ("old", "new", "said"),
    [
        ("from decimal", "import os\nfrom decimal", "not allowed"),
        ('"guarantor", "bool"', '"parent", "bool"', "inputs do not match"),
        ('outputs=("limit",)', 'outputs=("fee",)', "outputs do not match"),
        ('{"guarantor": g}', '{"guarantor": 1}', "not of the interface's kind"),
        ("* 3", "* 1", "fewer than 6"),
        ('x["guarantor"]', 'x["parent"]', "KeyError"),
    ],
)
def test_an_encoding_must_fit_its_interface(tmp_path, old, new, said):
    (tmp_path / "rules").mkdir()
    assert old in RULE
    (tmp_path / "rules" / "credit-limit.py").write_text(
        RULE.replace(old, new), encoding="utf-8"
    )
    packs._write(tmp_path / "gaps.json", {"credit-limit": []})
    problems = intake.check_encoded(DRAFTED, tmp_path)
    assert any(said in p for p in problems), problems


def test_an_input_that_can_be_absent_is_none(tmp_path):
    from cobol_archaeologist.rules import ANYTHING, Rule, Var

    rule = Rule(
        "r",
        "1#1",
        "1",
        "2026-01-01",
        inputs=(Var("last", "date"),),
        outputs=("ok",),
        readings={"only": lambda x: {"ok": ANYTHING}},
        probes=lambda: [{"last": None}] * 6,
        source="primary",
    )

    def said(meaning):
        spec = {
            "inputs": {"last": {"kind": "date", "meaning": meaning}},
            "outputs": {"ok": {"kind": "bool", "meaning": "x"}},
        }
        return intake.check_rule("r", spec, rule)

    assert said("Day of the last one; absent if there was none.") == []
    assert "not of the interface's kind" in said("Day of the last one.")[0]


def test_a_stopped_encoding_picks_up_where_it_was(pack, tmp_path):
    def careless(folder, n):
        _encoder(RULE)(folder, n)
        if folder.name == "encode-b1":
            (folder / "gaps.json").unlink()

    intake.sort(pack, True, work_dir=tmp_path / "s", run=Sessions(_sorter))
    p = packs.load(pack.folder)
    intake.draft(p, True, work_dir=tmp_path / "d", run=Sessions(_drafter))
    p = packs.load(pack.folder)
    work = tmp_path / "encode"
    with pytest.raises(RuntimeError, match="1 of 2 sessions failed") as error:
        intake.encode(p, True, work, run=Sessions(careless))
    assert str(work) in str(error.value)
    assert not (p.folder / "rules").exists()

    run = Sessions(_encoder(RULE))
    intake.encode(p, True, work, run=run)
    assert [f.name for f in run.folders] == ["encode-b1"]
    assert packs.load(p.folder).rule("credit-limit")


def test_the_encoders_get_the_same_task_and_no_verdicts(pack, tmp_path):
    _encoded(pack, tmp_path)
    a, b = (tmp_path / "encode" / f"encode-{side}1" for side in packs.SIDES)
    for name in ("TASK.md", "interface.json", "sources/credit-limit.md"):
        assert (a / name).read_bytes() == (b / name).read_bytes()
    text = (a / "sources" / "credit-limit.md").read_text(encoding="utf-8")
    assert "## Paragraph 3" in text and "shall not exceed" in text


# --------------------------------------------- the two encodings and a person


def test_two_encodings_that_agree(pack, tmp_path):
    p = _encoded(pack, tmp_path)
    assert intake.disagreements(p, "credit-limit") == []
    rule = p.rule("credit-limit")
    assert rule.source == "unapproved" and len(rule.readings) == 2
    assert rule.breaks_every_reading({"guarantor": False}, {"limit": Decimal(1501)})
    assert "differ on 0" in intake.review(p)


def test_a_disagreement_keeps_both_until_a_person_chooses(pack, tmp_path):
    p = _encoded(pack, tmp_path, RULE.replace("Decimal(1500)", "Decimal(1800)"))
    x, y = {"guarantor": False}, {"limit": Decimal(1600)}
    assert {d.kind for d in intake.disagreements(p, "credit-limit")} == {"every"}
    assert not p.rule("credit-limit").breaks_every_reading(x, y)
    text = intake.review(p)
    assert "The two encodings differ" in text and "shall not exceed" in text

    p.approve("credit-limit", "A. Person")
    p = packs.load(p.folder)
    assert p.approved_by("credit-limit")
    with pytest.raises(ValueError, match="a name and a reason"):
        intake.settle(p, "credit-limit", "a", "A. Person", "")
    intake.settle(p, "credit-limit", "a", "A. Person", "The text says $1,500.")
    p = packs.load(p.folder)
    assert p.rule("credit-limit").breaks_every_reading(x, y)
    assert p.approved_by("credit-limit") is None  # it was for both encodings
    assert "A. Person chose a: The text says $1,500." in intake.review(p)


def test_a_ruling_has_both_encodings_written_again(pack, tmp_path):
    wrong = RULE.replace("Decimal(1500)", "Decimal(1800)")
    p = _encoded(pack, tmp_path, wrong)
    intake.settle(p, "credit-limit", "b", "A. Person", "It looked right.")
    p = packs.load(p.folder)
    p.approve("credit-limit", "A. Person")
    p = packs.load(p.folder)
    with pytest.raises(ValueError, match="a name and a note"):
        intake.correct(p, "credit-limit", "A. Person", " ")
    intake.correct(p, "credit-limit", "A. Person", "The limit is $1,500.")

    def again(folder, n):
        text = (folder / "sources" / "credit-limit.md").read_text(encoding="utf-8")
        assert "Rulings that settle" in text and "The limit is $1,500." in text
        _encoder()(folder, n)

    work = tmp_path / "again"
    with pytest.raises(ValueError, match="no such rules"):
        intake.encode(p, True, work, Sessions(again), only=["other"])
    intake.encode(p, True, work, Sessions(again), only=["credit-limit"])
    p = packs.load(p.folder)
    assert p.choice("credit-limit") is None and p.approved_by("credit-limit") is None
    assert intake.disagreements(p, "credit-limit") == []
    assert "Ruling by A. Person: The limit is $1,500." in intake.review(p)


def test_an_encoding_is_judged_only_where_both_call_the_input_possible():
    [a] = packs.load("rbi").versions["otp-credit-cap"][-1:]
    b = packs.replace(a, valid=lambda x: x["credit"] != 1)
    both = packs.merge(a, b)
    assert a.valid({"fy_credits": Decimal(0), "credit": Decimal(1)})
    assert not both.valid({"fy_credits": Decimal(0), "credit": Decimal(1)})
    assert len(both.readings) == 2 * len(a.readings)


def test_values_have_the_interfaces_kind():
    fits = intake.kinds_fit
    assert fits(True, {"kind": "bool"}) and not fits(1, {"kind": "bool"})
    assert fits(3, {"kind": "int"}) and not fits(True, {"kind": "int"})
    assert fits(Decimal("1.5"), {"kind": "pct"}) and not fits(1.5, {"kind": "pct"})
    assert fits(dt.date(2026, 1, 1), {"kind": "date"})
    assert not fits("x", {"kind": "enum", "values": ["y"]})


def test_many_outcomes_are_sampled_and_few_are_all_tried():
    from cobol_archaeologist import blind

    few = [[1, 2, 3], ["a", "b"]]
    assert set(blind.outcomes(few)) == {(i, c) for i in (1, 2, 3) for c in "ab"}
    many = [list(range(40))] * 4
    tried = blind.outcomes(many)
    assert len(set(tried)) == blind.OUTCOMES and tried == blind.outcomes(many)
    assert all({combo[i] for combo in tried} == set(range(40)) for i in range(4))
