"""A3: the blind packet holds no encoding, and the comparison finds what differs."""

from __future__ import annotations

import dataclasses
import json
from decimal import Decimal
from pathlib import Path

import pytest

from cobol_archaeologist import blind, packs, rules

PACK = packs.load("rbi")
ROOT = Path(__file__).resolve().parents[1]


def test_packet_is_complete(tmp_path):
    blind.packet(tmp_path)
    spec = json.loads((tmp_path / "interface.json").read_text(encoding="utf-8"))
    assert set(spec) == set(PACK.versions) == set(PACK.excerpts)
    for rule_id, entry in spec.items():
        current = PACK.versions[rule_id][-1]
        assert list(entry["inputs"]) == [v.name for v in current.inputs]
        assert list(entry["outputs"]) == list(current.outputs)
        assert all(v["meaning"] for v in entry["inputs"].values())
        assert all(v["meaning"] for v in entry["outputs"].values())
        text = (tmp_path / "sources" / f"{rule_id}.md").read_text(encoding="utf-8")
        assert text.count("```") == 2 * len(PACK.excerpts[rule_id])
    assert (tmp_path / "TASK.md").exists() and (tmp_path / "documents.md").exists()


def test_packet_gives_no_encoding(tmp_path):
    """Nothing of our rules leaks into what the blind session reads, apart
    from the regulation text itself."""
    blind.packet(tmp_path)
    ours = (tmp_path / "interface.json").read_text(encoding="utf-8")
    ours += (tmp_path / "TASK.md").read_text(encoding="utf-8")
    ours += (tmp_path / "rulekit.py").read_text(encoding="utf-8")
    for leak in (
        rules.NOT_COUNTED,
        rules.COUNTED,
        "passed(",
        "add_months",
        "probes()",
        "sla_days",
    ):
        assert leak not in ours, leak
    for rule_id in PACK.versions:
        for version in PACK.versions[rule_id]:
            for reading in version.readings:
                assert reading not in ours, (rule_id, reading)
            for marks in version.marks.values():
                for mark in marks:
                    assert f" {mark} " not in ours, (rule_id, mark)


def test_kit_is_the_rulebook_core(tmp_path):
    blind.packet(tmp_path)
    namespace: dict = {}
    exec((tmp_path / "rulekit.py").read_text(encoding="utf-8"), namespace)  # noqa: S102
    assert set(namespace["Rule"].__dataclass_fields__) == set(
        rules.Rule.__dataclass_fields__
    )
    assert namespace["at_least"](5)(6) and not namespace["exactly"](1)(2)


def test_the_rulebook_agrees_with_itself():
    assert blind.compare(PACK.versions) == []


def test_a_changed_floor_is_found():
    def required(x):
        working = x["elapsed_days"] - x["weekend_days"] - x["holiday_days"]
        if x["outstanding"] > 0 or working <= 7:
            return {"penalty": rules.ANYTHING}
        return {"penalty": rules.at_least(400 * Decimal(working - 7))}

    theirs = dict(PACK.versions)
    current = theirs["closure-penalty"][-1]
    theirs["closure-penalty"] = [
        *theirs["closure-penalty"][:-1],
        dataclasses.replace(current, readings={"floor 400": required}),
    ]
    [found] = blind.compare(theirs)
    assert (found.rule, found.on, found.kind) == (
        "closure-penalty",
        PACK.anchor,
        "every",
    )
    assert any("penalty=499.99" in e for e in found.examples)


def test_versions_readings_and_invariance_are_compared():
    theirs = dict(PACK.versions)
    # One version instead of three, from the 2025 date only.
    theirs["grievance-ombudsman"] = [theirs["grievance-ombudsman"][-1]]
    # One counting reading instead of two.
    late = theirs["interest-free-period"][-1]
    theirs["interest-free-period"] = [
        *theirs["interest-free-period"][:-1],
        dataclasses.replace(late, readings={"one": late.readings[rules.NOT_COUNTED]}),
    ]
    # No invariance.
    nocap = theirs["no-capitalisation"][-1]
    theirs["no-capitalisation"] = [
        *theirs["no-capitalisation"][:-1],
        dataclasses.replace(nocap, invariant_to=()),
    ]
    kinds = {(d.rule, d.kind) for d in blind.compare(theirs)}
    assert ("grievance-ombudsman", "version") in kinds
    assert ("interest-free-period", "every") in kinds
    assert ("no-capitalisation", "invariance") in kinds


def test_load_rebuilds_a_blind_rulebook(tmp_path):
    blind.packet(tmp_path)
    (tmp_path / "blind_rules.py").write_text(
        "from decimal import Decimal\n"
        "from rulekit import Rule, Var, exactly, ANYTHING\n"
        "def req(x):\n"
        "    return {'is_bo': exactly(True)} if max(x['capital_pct'], "
        "x['profit_pct']) > Decimal(10) else {}\n"
        "VERSIONS = {'bo-partnership': [Rule(id='bo-partnership', "
        "record='KYC-bo-threshold', cite='x', effective='2025-11-28', "
        "inputs=(Var('capital_pct', 'pct'), Var('profit_pct', 'pct')), "
        "outputs=('is_bo',), readings={'more than 10': req}, "
        "probes=lambda: [{'capital_pct': Decimal('10.01'), 'profit_pct': Decimal(0)}])]}\n",
        encoding="utf-8",
    )
    theirs = blind.load(tmp_path / "blind_rules.py")
    assert isinstance(theirs["bo-partnership"][0], rules.Rule)
    found = blind.compare_rule(
        "bo-partnership", PACK.versions["bo-partnership"], theirs["bo-partnership"]
    )
    # Ours has versions from 2016 and 2023 that theirs lacks; on the anchor they agree.
    assert {d.kind for d in found} == {"version"}
    assert all(d.on < PACK.anchor for d in found)


A3 = ROOT / "data" / "blind" / "A3"


def test_a3_ours_never_breaks_every_reading_where_the_blind_does_not():
    # The blind session's rulebook (session 2 re-ran two rules whose sources
    # session 1 got wrong). After A3 no input makes ours break every reading
    # where theirs does not, and what remains is the resolved list.
    theirs = blind.load(A3 / "session1" / "blind_rules.py")
    theirs |= blind.load(A3 / "session2" / "blind_rules.py")
    found = [d for d in blind.compare(theirs) if d.rule in theirs]  # A17 rules later
    assert not [
        d
        for d in found
        if d.kind == "every" and d.detail.endswith("ours True, theirs False")
    ]
    resolved = json.loads((A3 / "compare.json").read_text(encoding="utf-8"))

    def key(d: dict) -> tuple:
        return (d["rule"], d["on"], d["kind"], d["detail"], d["count"])

    assert sorted(key(d.to_json()) for d in found) == sorted(key(d) for d in resolved)


def test_every_excerpt_names_one_chunk(tmp_path):
    # A chunk id can be shared (A3's first packet took a preamble paragraph
    # for the definitions); packet() refuses any excerpt that is ambiguous.
    blind.packet(tmp_path)
    bo = (tmp_path / "sources" / "bo-partnership.md").read_text(encoding="utf-8")
    assert "more than 15 per cent" in bo
    ovd = (tmp_path / "sources" / "ovd-list.md").read_text(encoding="utf-8")
    assert "does not have an updated address" in ovd


def test_packet_for_some_rules(tmp_path):
    blind.packet(tmp_path, ["ovd-list"])
    assert [p.name for p in (tmp_path / "sources").iterdir()] == ["ovd-list.md"]
    assert list(json.loads((tmp_path / "interface.json").read_text())) == ["ovd-list"]


@pytest.mark.parametrize(
    ("task", "ids"),
    [
        ("A17", {"ckycr-upload", "stale-instrument", "terms-change-notice"}),
        (
            "A19",
            {
                "otp-balance-cap",
                "otp-credit-cap",
                "otp-one-year",
                "small-account-limits",
                "small-account-period",
                "low-risk-grace",
            },
        ),
    ],
)
def test_later_rules_never_break_every_reading_where_the_blind_does_not(task, ids):
    # Rules added after A3, each set encoded blind from its own packet. What
    # remains is the recorded list (docs/tasks/A17.md, A19.md).
    folder = ROOT / "data" / "blind" / task
    theirs = blind.load(folder / "session" / "blind_rules.py")
    assert set(theirs) == ids
    found = [d for d in blind.compare(theirs) if d.rule in theirs]
    assert not [
        d
        for d in found
        if d.kind == "every" and d.detail.endswith("ours True, theirs False")
    ]
    resolved = json.loads((folder / "compare.json").read_text(encoding="utf-8"))

    def key(d: dict) -> tuple:
        return (d["rule"], d["on"], d["kind"], d["detail"], d["count"])

    assert sorted(key(d.to_json()) for d in found) == sorted(key(d) for d in resolved)
