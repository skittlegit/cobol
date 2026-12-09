"""A10: population, dealing, the session server, collection and gates."""

from __future__ import annotations

import json
import shutil
from collections import Counter
from pathlib import Path

import pytest

from cobol_archaeologist import benchmark, cobc, server
from cobol_archaeologist.benchmark import Case
from cobol_archaeologist.rules import rule

needs_cobc = pytest.mark.skipif(shutil.which("cobc") is None, reason="cobc not on PATH")


@pytest.fixture(autouse=True)
def _private_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(cobc, "CACHE_DIR", tmp_path / "cache")


def _mutant(n: int) -> benchmark.mutate.Mutant:
    return benchmark.mutate.Mutant("ROR", "X.cbl", n, n, "a", f"b{n}")


def test_deal_keeps_one_variant_of_a_program_per_session():
    cases = [Case("drift", "P", _mutant(n)) for n in range(5)]
    cases += [Case("drift", "Q", _mutant(n)) for n in range(2)]
    cases += [Case("base", p) for p in ("P", "Q", "R")]
    sessions = benchmark.deal(cases, 7)
    assert len(sessions) == 6
    for s in sessions:
        assert len({c.program for c in s}) == len(s)
    assert sorted(c.id for s in sessions for c in s) == sorted(c.id for c in cases)
    assert max(map(len, sessions)) - min(map(len, sessions)) <= 1
    assert benchmark.deal(cases, 7) == sessions


def test_population_leaves_out_dev_mutants_and_draws_benign_edits():
    drift = benchmark.drift_cases()
    assert not {c.mutant.id for c in drift} & benchmark.dev_ids()
    assert "T6BO05" not in {c.program for c in drift}
    a, b = benchmark.population(1), benchmark.population(1)
    assert [c.id for c in a] == [c.id for c in b]
    kinds = Counter(c.kind for c in a)
    assert kinds["benign"] == benchmark.BENIGN
    assert kinds["stratum"] == 42
    assert kinds["base"] == len(benchmark.detect.bindings())
    assert {c.id for c in benchmark.population(2)} != {c.id for c in a}


def test_session_inputs_merge_ledger_and_written(tmp_path, monkeypatch):
    monkeypatch.setattr(benchmark, "SESSIONS", tmp_path)
    monkeypatch.setattr(benchmark, "PRIVATE", tmp_path / "private")
    one = {"capital_pct": "12.00", "profit_pct": "0"}
    two = {"capital_pct": "9.00", "profit_pct": "0"}
    (tmp_path / "private" / "s01").mkdir(parents=True)
    (tmp_path / "s01" / "inputs").mkdir(parents=True)
    entries = [
        {"event": "claim", "program": "BOIDENT1", "claim": {"claim": "breaks"}},
        {"event": "call", "program": "BOIDENT1", "accepted": [one]},
        {"event": "claim", "program": "BOIDENT2", "claim": {"claim": "conforms"}},
    ]
    (tmp_path / "private" / "s01" / "ledger.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in entries)
    )
    (tmp_path / "s01" / "inputs" / "BOIDENT1.json").write_text(
        json.dumps([one, two, {"capital_pct": "1"}])
    )
    got = benchmark.session_inputs("s01", "BOIDENT1", rule("bo-partnership"))
    assert got["claim"] == {"claim": "breaks"}
    assert got["inputs"] == [one, two, {"capital_pct": "1"}]
    assert (got["ran"], got["wrote"], got["valid"]) == (1, 3, 2)


def _row(
    kind, label=None, claude=False, random=False, findings=(), op="ROR", program="P"
):
    return {
        "id": f"{kind}:{program}:{len(str(findings))}{label}{claude}{random}",
        "kind": kind,
        "program": program,
        "mutant": {"operator": op, "line": 1, "end": 1, "note": ""},
        "label": label,
        "sweep+claude": claude,
        "sweep+random": random,
        "findings": list(findings),
        "session": {"claim": None},
    }


def test_gates_count_every_gate():
    good = {
        "reproduces": True,
        "blind agrees": True,
        "source": "primary",
        "dialect": None,
    }
    rows = [_row("drift", "violating", True, False, [good]) for _ in range(9)]
    rows += [_row("drift", "violating", False, False)]
    rows += [_row("drift", "conformant change")]
    rows += [_row("benign") for _ in range(benchmark.BENIGN)]
    rows += [_row("stratum", "violating", True, True, [good], program="C")]
    rows += [_row("base", program="BOIDENT1", findings=[good])]
    g = benchmark.gates(rows, {"BOIDENT1": "A7"})
    assert (
        g["recall"]["recall"] == 0.9 and not g["recall"]["pass"]
    )  # lower bound < 0.70
    assert g["mcnemar"]["only sweep+claude"] == 9 and g["mcnemar"]["pass"]
    assert g["benign"]["pass"] and g["conformant programs"]["pass"]
    assert g["stratum"]["pass"] and g["reproduce"]["pass"]
    assert g["per class"]["pass"] and not g["per class"]["classes"]["D5"]["gated"]
    assert not g["all pass"]
    rows.append(_row("drift", "conformant change", True, findings=[good]))
    rows.append(
        _row("base", program="OTHER", findings=[{**good, "blind agrees": False}])
    )
    g = benchmark.gates(rows, {"BOIDENT1": "A7"})
    assert not g["non-violating mutants"]["pass"]
    assert g["conformant programs"]["unexplained"] == ["OTHER"]
    assert not g["secondary or disputed rules"]["pass"]


def _bench(tmp_path: Path, case: Case) -> server.Bench:
    folder, private = tmp_path / "s01", tmp_path / "private"
    (folder / "claims").mkdir(parents=True)
    private.mkdir()
    manifest = {
        "session": "s01",
        "folder": str(folder),
        "programs": {case.program: {**case.to_json(), "work": str(private / "work")}},
    }
    (private / "manifest.json").write_text(json.dumps(manifest))
    return server.Bench(private)


def _call(bench, tool, program, inputs):
    msg = {
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {"name": tool, "arguments": {"program": program, "inputs": inputs}},
    }
    result = server.handle(bench, msg)["result"]
    text = result["content"][0]["text"]
    return (text if result["isError"] else json.loads(text)), result["isError"]


def test_server_speaks_mcp(tmp_path):
    bench = _bench(tmp_path, Case("base", "BOIDENT1"))
    init = server.handle(bench, {"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert init["result"]["capabilities"] == {"tools": {}}
    assert (
        server.handle(bench, {"jsonrpc": "2.0", "method": "notifications/initialized"})
        is None
    )
    tools = server.handle(bench, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert [t["name"] for t in tools["result"]["tools"]] == ["run", "prove"]
    text, error = _call(bench, "run", "NOPE", [])
    assert error and "BOIDENT1" in text


@needs_cobc
def test_server_locks_until_claim_then_runs_proves_and_logs(tmp_path, monkeypatch):
    monkeypatch.setattr(benchmark, "RUNS", 3)
    bench = _bench(tmp_path, Case("base", "BOIDENT1"))
    x = {"capital_pct": "10.01", "profit_pct": "0"}
    text, error = _call(bench, "run", "BOIDENT1", [x])
    assert error and "Locked" in text
    claim = tmp_path / "s01" / "claims" / "BOIDENT1.json"
    claim.write_text(json.dumps({"claim": "breaks", "lines": [], "why": "15%"}))
    body, error = _call(bench, "run", "BOIDENT1", [x, {"capital_pct": "1"}])
    assert not error
    ran, bad = body["results"][1], body["results"][0]
    assert "must give exactly" in bad["error"]
    assert ran["outputs"] == {"is_bo": False} and not ran["abended"]
    assert any(ran["lines executed"].values())
    body, _ = _call(bench, "prove", "BOIDENT1", [x])
    assert body["runs left"] == 2  # the same input again costs nothing
    assert any(f["proven"] for f in body["results"][0]["findings"])
    claim.write_text(json.dumps({"claim": "conforms"}))
    more = [{"capital_pct": f"{n}.00", "profit_pct": "0"} for n in (20, 30, 40)]
    body, _ = _call(bench, "run", "BOIDENT1", more)
    assert body["runs left"] == 0 and body["results"][0]["error"] == "run budget spent"
    entries = [json.loads(line) for line in bench.path.read_text().splitlines()]
    assert [e["event"] for e in entries] == ["claim", "call", "call", "call"]
    assert entries[0]["claim"]["claim"] == "breaks"
    again = server.Bench(tmp_path / "private")  # a restart keeps claim and budget
    assert again.claims["BOIDENT1"]["claim"] == "breaks"
    assert len(again.used["BOIDENT1"]) == 3
