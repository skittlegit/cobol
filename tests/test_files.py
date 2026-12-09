"""Files: definitions from SELECT and FD, indexed files built and read back."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from cobol_archaeologist import cobc, files

FIXTURES = Path(__file__).parent / "fixtures" / "cobc"
CARDDEMO = Path(__file__).resolve().parents[1] / "data" / "corpora" / "carddemo" / "app"
needs_cobc = pytest.mark.skipif(shutil.which("cobc") is None, reason="cobc not on PATH")


@pytest.fixture(autouse=True)
def _private_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(cobc, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(files, "LOADER_DIR", tmp_path / "loaders")


def _defs():
    return files.definitions((FIXTURES / "IDXRD.cbl").read_text())


def test_definitions_read_select_and_fd():
    defs = _defs()
    acct, out = defs["ACCT-FILE"], defs["OUT-FILE"]
    assert (acct.assign, acct.organization, acct.access) == (
        "ACCTFILE",
        "indexed",
        "random",
    )
    assert acct.length == 5 + 3 + 4 + 10  # S9(5)V99 COMP-3 takes 4 bytes
    assert acct.key == files.Key("FD-ACCT-ID", 0, 5)
    assert acct.alternates == (files.Key("FD-ACCT-GROUP", 5, 3, True),)
    assert acct.status == "WS-ACCT-STAT"
    assert acct.items["FD-ACCT-NAME"] == (12, 10)
    assert (out.assign, out.organization, out.length) == ("OUTFILE", "sequential", 20)


def test_fixed_records_and_text_records():
    assert files.fixed([b"AB", b"C"], 3) == b"AB C  "
    assert files.text_records(b"ONE\r\nTWO\n\n") == [b"ONE", b"TWO"]
    with pytest.raises(ValueError):
        files.fixed([b"ABCD"], 3)


def _record(acct: str, group: str, name: str) -> bytes:
    return (
        acct.encode() + group.encode() + b"\x00\x12\x34\x5c" + name.ljust(10).encode()
    )


@needs_cobc
def test_indexed_file_is_built_read_and_round_trips():
    defs = _defs()
    rows = [_record("00002", "GRB", "BETA"), _record("00001", "GRA", "ALPHA")]
    prepared = files.prepare(defs, {"ACCT-FILE": rows})
    build = cobc.compile_program(FIXTURES / "IDXRD.cbl")
    assert build.ok, build.messages
    run = cobc.run(build, lines=["00002"], files=prepared)
    assert "NAME=BETA" in run.stdout
    assert "BAL=+0012345" in run.stdout  # packed: leading sign, implied point
    assert files.read(defs["OUT-FILE"], run.files) == [b"BETA".ljust(20)]
    missing = cobc.run(build, lines=["00003"], files=prepared)
    assert "STATUS=23" in missing.stdout
    # Read back in key order, byte for byte.
    assert files.read(defs["ACCT-FILE"], prepared) == sorted(rows)


@needs_cobc
def test_duplicate_primary_keys_are_refused():
    defs = _defs()
    with pytest.raises(ValueError, match="failed"):
        files.prepare(defs, {"ACCT-FILE": [_record("00001", "A", "X")] * 2})
