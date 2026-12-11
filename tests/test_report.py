"""A12: the report is generated and current."""

from __future__ import annotations

from cobol_archaeologist import report


def test_report_is_current():
    assert report.OUT.read_text(encoding="utf-8") == report.render(), (
        "docs/report.md is stale: run python -m cobol_archaeologist.report"
    )


def test_coverage_counts_every_paragraph_of_both_documents():
    rows = report.coverage()
    assert {r["document"] for r in rows} == {title for title, _ in report.DOCS.values()}
    assert sum(r["paragraphs"] for r in rows) == 755
    assert sum(r["encoded"] for r in rows) == 24
    assert all(r["category"] in ("decisions", "mixed", "none") for r in rows)


def test_real_findings_include_the_later_ones():
    names = {f["program"] for f in report.real_findings()}
    assert {"T6BO05", "CBTRN02C", "CBACT04C", "BOIDENT1"} <= names
