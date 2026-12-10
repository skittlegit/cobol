"""A13: the conformant-programs gate, run again."""

from __future__ import annotations

import json
from collections import Counter

from cobol_archaeologist import benchmark, fix, recheck


def test_cases_are_every_program_without_a_known_defect_and_every_patch():
    cases = recheck.cases()
    kinds = Counter(c.kind for c in cases)
    assert kinds["patched"] == len(fix.patches()) - len(recheck.AFTER_FREEZE) == 34
    assert len({c.program for c in cases}) == len(cases)
    originals = {c.program for c in cases if c.kind == "base"}
    assert not originals & set(recheck.KNOWN)
    assert {"CBTRN02C", "T6BO05", "BOIDENT1"} <= set(recheck.KNOWN)
    assert "CBACT04C" not in {c.program for c in cases}  # patched after the freeze


def test_deal_puts_every_case_in_one_session_of_at_most_the_limit():
    cases = recheck.cases()
    sessions = recheck.deal(cases, 7)
    assert all(len(s) <= recheck.PER_SESSION for s in sessions)
    ids = [c.id for s in sessions for c in s]
    assert sorted(ids) == sorted(c.id for c in cases)
    assert [[c.id for c in s] for s in recheck.deal(cases, 7)] == [
        [c.id for c in s] for s in sessions
    ]


def test_packet_notes_never_name_the_patch():
    notes = recheck.notes()
    for p in fix.patches():
        patch = json.loads(p.read_text(encoding="utf-8"))
        shown = notes.get(p.stem, patch.get("binding", {}).get("notes", ""))
        assert "patch" not in shown.lower() and "A11" not in shown, p.stem


def test_a_patched_session_folder_is_blind(tmp_path):
    cases = [benchmark.Case("patched", "CLOSPEN2"), benchmark.Case("base", "KYCSCHED1")]
    assert benchmark.write_session("s01", cases, tmp_path, recheck.notes()) == []
    folder = tmp_path / "s01" / "programs" / "CLOSPEN2"
    assert {"CALDLYW.cpy", "CALDLYP.cpy", "CLOSPEN2.cbl"} <= {
        f.name for f in folder.iterdir()
    }
    binding = json.loads((folder / "binding.json").read_text())
    assert any(line["field"] == "CD-HOLIDAY" for line in binding["accept"])
    for f in (tmp_path / "s01").rglob("*"):
        if f.is_file():
            assert "patch" not in f.read_text(errors="replace").lower(), f
    manifest = json.loads((tmp_path / "private" / "s01" / "manifest.json").read_text())
    assert manifest["programs"]["CLOSPEN2"]["kind"] == "patched"


def test_gate_fails_on_any_proven_finding():
    rows = [
        {"id": "base:A:-", "kind": "base", "findings": []},
        {"id": "patched:B:-", "kind": "patched", "findings": []},
    ]
    assert recheck.gate(rows)["pass"]
    rows[1]["findings"] = [{"inputs": {}}]
    g = recheck.gate(rows)
    assert not g["pass"] and g["with proven findings"] == ["patched:B:-"]
