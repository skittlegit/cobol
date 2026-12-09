"""CardDemo's batch programs, run on their shipped data under GnuCOBOL."""

from __future__ import annotations

import shutil

import pytest

from cobol_archaeologist import cobc, files
from cobol_archaeologist.corpus import Corpus

CARDDEMO = Corpus("carddemo")
pytestmark = [
    pytest.mark.skipif(shutil.which("cobc") is None, reason="cobc not on PATH"),
    pytest.mark.skipif(not CARDDEMO.available(), reason="run scripts/fetch_corpora.sh"),
]


@pytest.mark.parametrize("name", list(CARDDEMO.spec["batch"]))
def test_batch_program_runs_or_fails_for_its_recorded_reason(name):
    spec = CARDDEMO.spec["batch"][name]
    expect = spec.get("expect")
    if expect == "compile error":
        assert not CARDDEMO.build(name).ok
        return
    outcome = CARDDEMO.run(name)
    if expect == "runtime error":
        assert outcome.run.exit_code != 0
        return
    assert outcome.run.exit_code == spec.get("exit", 0), outcome.run.stderr
    assert f"END OF EXECUTION OF PROGRAM {name}" in outcome.run.stdout


def test_signs_in_shipped_data_are_made_native():
    record = files.text_records(
        (CARDDEMO.root / "data/ASCII/acctdata.txt").read_bytes()
    )[0]
    fixed = files.native_signs(record, CARDDEMO.layout("ACCTFILE"))
    assert record[23:24] == b"{" and fixed[23:24] == b"0"  # ACCT-CURR-BAL, +0
    assert len(fixed) == len(record)


def test_posting_updates_files_that_the_report_then_reads():
    posted = CARDDEMO.run("CBTRN02C")
    assert "TRANSACTIONS REJECTED  :000000038" in posted.run.stdout
    transactions = posted.records("TRANSACT-FILE")
    assert len(transactions) == 262
    rejects = posted.records("DALYREJS-FILE")
    assert {r[350:354] for r in rejects} == {b"0102"}  # over the limit
    report = CARDDEMO.run("CBTRN03C", records={"TRANSACT-FILE": transactions})
    assert len(report.records("REPORT-FILE")) > 10


def test_interest_run_takes_its_date_as_a_jcl_parm():
    outcome = CARDDEMO.run("CBACT04C")
    interest = outcome.records("TRANSACT-FILE")
    assert len(interest) == 50
    assert interest[0].startswith(b"2022-07-21")  # the PARM date in the id


def test_traced_lines_are_statements_in_the_source():
    outcome = CARDDEMO.run("CBTRN02C", trace=True)
    source = CARDDEMO.program("CBTRN02C").read_text(errors="replace").splitlines()
    steps = [s for s in outcome.run.trace or () if s.file == "CBTRN02C.CBL"]
    assert steps
    for step in steps:
        text = source[step.line - 1][6:72].upper()
        word = (
            step.name if step.statement in ("Paragraph", "Section") else step.statement
        )
        if step.statement in ("Entry", "Exit"):
            continue
        assert word.split()[0] in text, (step, text)
    reached = {p for p in outcome.run.paragraphs()}
    assert "1500-B-LOOKUP-ACCT" in reached and "2000-POST-TRANSACTION" in reached
    assert cobc.TRACE_FLAG in outcome.build.flags
