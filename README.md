# COBOL Archaeologist

Finds where COBOL banking code has drifted from the RBI regulations it was
built to satisfy (stale thresholds, missing checks, contradictions, stale
reference data, boundary errors, dead compliance code) and proves each
finding by running the program under GnuCOBOL.

A finding is a concrete input on which the program breaks an executable rule.
The rule, not a model, says what the regulation requires; the GnuCOBOL run
says what the program does. Claude does the rest: it encodes the clauses,
binds rules to programs, writes inputs for paths the sweep misses, and
patches what it finds. No other model is used.

## Results

The full report is [docs/report.md](docs/report.md), generated from the
committed results. In short:

- **Real defects:** 36 proven findings on 35 unmodified programs. They
  include a beneficial-owner threshold left at 15% after the 2023 cut to 10%,
  card-closure penalties still paid per working day of delay after the 2024
  change to per calendar day, and two CardDemo
  defects: CBACT04C's interest base and a CBTRN02C balance field one digit
  too small, which lets a balance of 1,000,000,000.00 or more pass the credit
  limit.
- **Blind benchmark:** 7 of 9 pre-registered gates pass on the test seed.
  Recall on planted violating drift is 126/126, there are no findings on 100
  benign edits, and every finding reproduces. Two gates failed:
  - CBTRN02C, counted as conformant, held the real defect above. Rerun
    blind on a new seed (A13), with the 34 patched programs added, the gate
    passes: no finding on 68 programs.
  - Claude's inputs tie random inputs on planted drift. They made the
    difference only on real code. A power test shows this gate cannot pass
    on these programs, so it was not rerun.
- **Contradiction drift (A15):** a D3 operator, missing from the first
  benchmark, is found on 8 of 11 violating sites with no false alarms. A
  bypass proof (skipping a check the previous version ran is the defect)
  finds all 18 violating third-party sites, 13 before; this is post hoc.
- **Drift in programs that already have a defect (A16):** 212 of 212
  found. The false-alarm gate failed on 3 changes that carried LATEFEE1's
  own defect, fixed after the run.
- **Patches:** all 35 defective programs are patched. Each patch passes
  a gate: the original fails, the patch fixes it, and no other output
  changes.
- **New rules (A17):** three more paragraphs, each encoded twice (once
  blind). On nine new programs, 6 of 6 defects are found with no false
  alarm, but the drift class is wrong on all 6.
- **KYC account rules (A19):** six more, with a classifier for date
  rules. On nineteen new programs, 13 of 13 defects are found with no
  false alarm, and 10 of 13 get the intended drift class.
- **Mainframe check (A18):** 1032 cases from 67 programs packaged as z/OS
  jobs; not yet run on a mainframe.
- **Coverage:** 30 of the 755 numbered paragraphs of the two 2025 Directions
  are encoded. Only 72 sit in a chapter made wholly of computed decisions.

Method, gates and every task: [docs/plan.md](docs/plan.md) and
[STATUS.md](STATUS.md). The earlier version is on `master`.

## Setup

Needs WSL (Ubuntu) with GnuCOBOL 3.2.0, Python 3.12 and `uv`. Run everything
inside WSL; native Windows GnuCOBOL can hang.

```bash
bash scripts/fetch_corpora.sh                       # CardDemo and CBSA
wsl -d Ubuntu -- bash scripts/wsl_run.sh pytest -q
```

## Running it

Each step is a module, run inside WSL with `scripts/wsl_run.sh`:

```bash
wsl -d Ubuntu -- bash scripts/wsl_run.sh cobol_archaeologist.detect           # A7: every bound program
wsl -d Ubuntu -- bash scripts/wsl_run.sh cobol_archaeologist.detect CLOSPEN1  # one program
wsl -d Ubuntu -- bash scripts/wsl_run.sh cobol_archaeologist.fix              # A11: the patch gate
wsl -d Ubuntu -- bash scripts/wsl_run.sh cobol_archaeologist.report           # regenerate docs/report.md
```

Detection results go to `data/detect/`, patches and their gate results to
`data/fix/`. The blind benchmark (`cobol_archaeologist.benchmark`) needs
headless Claude sessions; how they were run is in
[docs/tasks/A10.md](docs/tasks/A10.md).

## Licence

MIT. CardDemo (Apache-2.0) and CBSA (EPL-2.0) are fetched, not included.
