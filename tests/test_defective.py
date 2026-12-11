"""A16: planted drift in programs that already have a real defect."""

from __future__ import annotations

import shutil

import pytest

from cobol_archaeologist import cobc, defective, stratum

needs_cobc = pytest.mark.skipif(shutil.which("cobc") is None, reason="cobc not on PATH")


@pytest.fixture(autouse=True)
def _cache(tmp_path, monkeypatch):
    monkeypatch.setattr(cobc, "CACHE_DIR", tmp_path / "cache")


def test_the_census_is_the_seed_programs_with_a_real_defect():
    names = defective.programs()
    assert {"CLSRUN7", "BOIDENT1", "T6BO05"} <= set(names)
    assert "CBACT04C" not in names  # the stratum's


@needs_cobc
def test_failing_inputs_are_left_out_one_by_one_not_by_run(tmp_path):
    # CLSRUN7 reads only the elapsed days, not the weekend or holiday count,
    # so inputs differing only in those share a run. The original fails some of them; a later threshold fails
    # the rest, which only per-input exclusion keeps.
    _, program, _ = stratum._setup("CLSRUN7")
    edited = tmp_path / program.name
    text = program.read_text()
    assert text.count("IF WS-CLOSE-DAYS > 7") == 1
    edited.write_text(text.replace("IF WS-CLOSE-DAYS > 7", "IF WS-CLOSE-DAYS > 8"))
    by_run = stratum.detected("CLSRUN7", edited, by="run")
    by_input = stratum.detected("CLSRUN7", edited, by="input")
    assert not any(f.proven for f in by_run.findings)
    assert any(f.proven for f in by_input.findings)


@needs_cobc
def test_an_invariance_the_original_already_breaks_is_not_the_variants(tmp_path):
    # LATEFEE1 charges on the total amount due; a variant with another rate
    # breaks the same invariance, which is the original's defect, not its own.
    _, program, _ = stratum._setup("LATEFEE1")
    edited = tmp_path / program.name
    text = program.read_text()
    assert text.count("VALUE .030.") == 1
    edited.write_text(text.replace("VALUE .030.", "VALUE .031."))
    check = stratum.detected("LATEFEE1", edited, bypass=True)
    assert not any(f.kind == "invariance" for f in check.findings)
    assert not any(f.proven for f in check.findings)
