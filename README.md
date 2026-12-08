# COBOL Archaeologist

Finds where COBOL banking code has drifted from the RBI regulations it was
built to satisfy (stale thresholds, missing checks, contradictions, stale
reference data, boundary errors, dead compliance code) and proves each
finding by running the program under GnuCOBOL.

A finding is a concrete input on which the program breaks an executable rule.
The rule, not a model, says what the regulation requires; the GnuCOBOL run
says what the program does.

This branch (`main`) is a redo in progress. See [STATUS.md](STATUS.md) and
[docs/plan.md](docs/plan.md). The earlier version is on `master`.

## Setup

Needs WSL (Ubuntu) with GnuCOBOL 3.2.0, Python 3.12 and `uv`.

```bash
bash scripts/fetch_corpora.sh
wsl -d Ubuntu -- bash scripts/wsl_run.sh pytest -q
```

## Licence

MIT. CardDemo (Apache-2.0) and CBSA (EPL-2.0) are fetched, not included.
