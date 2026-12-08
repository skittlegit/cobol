"""Every pinned regulation PDF is present and matches its sha256."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

SOURCES = Path(__file__).resolve().parents[1] / "data" / "regulations" / "sources"


def _entries() -> list[dict]:
    return json.loads((SOURCES / "MANIFEST.json").read_text(encoding="utf-8"))[
        "entries"
    ]


def test_pinned_pdfs_match_their_hashes():
    pinned = [entry for entry in _entries() if entry["status"] == "pinned"]
    assert len(pinned) == 8
    for entry in pinned:
        data = (SOURCES / entry["file"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == entry["sha256"], entry["file"]
        assert len(data) == entry["bytes"]


def test_unpinned_entries_have_no_file():
    for entry in _entries():
        if entry["status"] != "pinned":
            assert entry["file"] is None


def test_every_pdf_is_in_the_manifest():
    listed = {entry["file"] for entry in _entries()}
    assert {path.name for path in SOURCES.glob("*.pdf")} <= listed
