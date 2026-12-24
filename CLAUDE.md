# CLAUDE.md: COBOL Archaeologist (`main`)

## What this is

A system that finds where COBOL banking code has drifted from the RBI
regulations it implements, and proves each finding by running the program
under GnuCOBOL. Claude does all the work; GnuCOBOL and an executable rulebook
decide every verdict. Drift classes D1–D6 (D7 is conformant) are defined in
`docs/plan.md`.

`master` holds the earlier version (v2.0.0, frozen). This branch shares no
history with it.

## Where things are

| Path | What it is |
| --- | --- |
| `STATUS.md` | Every task, its state, and the current result. Source of truth. |
| `docs/plan.md` | Goal, method, tasks, gates, risks. |
| `docs/tasks/<ID>.md` | One file per task: goal, done-when, result. |
| `docs/research/` | The research review behind the plan, with its notes. |
| `packs/rbi/` | The RBI regulation pack: pinned PDFs, text, clause records, one file per rule, approvals (`docs/tasks/A20.md`). |
| `packs/regz/` | A22: US Regulation Z, made by the intake pipeline, four rules corrected in A25; no rule approved. |
| `data/intake/` | A21: the RBI Directions through the same pipeline, scored against `packs/rbi/`; A22's correction trial. |
| `data/programs/` | Seed and temporal COBOL programs and copybooks. |
| `data/corpora/` | CardDemo and CBSA, fetched by `scripts/fetch_corpora.sh`, never committed. |
| `data/blind/` | Blind sessions: packets, their rulebooks, notes and transcripts. |
| `data/bindings/` | One binding per bound program; `unbound.json` gives every other program a reason. |
| `data/detect/` | The A7 detection results over every bound program. |
| `data/directed/` | A8: Claude's inputs session, coverage and the equal-budget comparison. |
| `data/stratum/` | A9: the third-party stratum's mutant sites, sorted before scoring. |
| `data/benchmark/` | A10: preliminary labels, the test draw, scores and results. |
| `data/fix/` | A11: one patch per defective program, added copybooks, the patch-gate results. |
| `data/report/` | A12: the chapter triage behind the coverage table. |
| `data/recheck/` | A13: packet notes, the power test, the draw, scores and sessions. |
| `data/planted/` | A14: the draw, scores, sessions and the user's changed copies. |
| `data/contradiction/` | A15: the D3 census and the stratum scored with the bypass. |
| `data/defective/` | A16: the drift census in programs with a real defect. |
| `data/growth/` | A17: bindings, defect key and results for the programs in `data/programs/growth/`. |
| `data/accounts/` | A19: bindings, defect key and results for the programs in `data/programs/accounts/`. |
| `data/expert/` | A24: A23's ten questions, answered by an agent in a sandbox. |
| `data/mainframe/` | A18: the cases replayed on z/OS and what GnuCOBOL gave. |
| `docs/report.md` | The generated report; regenerate, never edit. |
| `vendor/tree-sitter-cobol/` | The pinned grammar. |

Source (`src/cobol_archaeologist/`):
- **Oracle and harness:** `cobc.py` (GnuCOBOL: builds, runs, traces,
  linking, PARM driver), `files.py` (file definitions, indexed loader),
  `corpus.py` (corpus programs on their data, spec in `data/harness/`),
  `layout.py` (PICTURE, encode and decode, store and load, record offsets).
- **Rules and proof:** `rules.py` (the rule template), `packs.py` (regulation
  packs: loading, approval), `bind.py` (rule ↔ program
  bindings, through ACCEPT and DISPLAY or through files), `sweep.py`
  (boundary inputs), `prove.py` (findings and containment), `feasibility.py`
  (the A1 run), `detect.py` (bind, sweep, prove and classify every bound
  program).
- **New regulations:** `intake.py` (A21: a document to a pack: new, sort, draft,
  encode twice, review, settle, correct), `intake_eval.py` (A21: its score
  against the RBI pack), `answer_key.py` (A22: its score against a regulator's
  own examples). Sessions run only with `--send`; only a person settles,
  corrects or approves.
- **Parser:** `cleaner.py` (preprocessor), `grammar.py`, `copybooks.py`,
  `paragraphs.py`.
- **Static analysis:** `static.py` (reachability, dependence, constants,
  binding suggestions), over `dataflow.py` (fields, def/use) and `slicer.py`
  (the statement model).
- **Evaluation:** `blind.py` (the blind second encoding: packet and
  comparison), `mutate.py` (mutation operators, benign edits, change events),
  `directed.py` (Claude's inputs: packet, coverage, equal-budget comparison),
  `stratum.py` (the third-party stratum), `benchmark.py` (A10: cases,
  labels, sessions, gates), `server.py` (the blind session's MCP tools).
- **Fix and report:** `fix.py` (A11: patches and the patch gate),
  `report.py` (A12: `docs/report.md` from committed results), `recheck.py`
  (A13: the conformant-programs gate, run again), `planted.py` (A14:
  defects the user plants, the kit and its scoring), `contradiction.py`
  (A15: the D3 census and the bypass proof), `defective.py` (A16: drift in
  programs that already have a defect), `growth.py` (A17 and A19: new rules on new
  programs), `mainframe.py` (A18: the same
  runs on IBM Enterprise COBOL: cases, JCL, comparison).
- **Shared:** `refs.py` (shared shapes), `stats.py`.

## Rules

1. **Proof only.** No finding without a GnuCOBOL run that breaks a rule. The
   rulebook computes the required outcome; Claude never writes it.
2. **Every reading.** A finding must break every reasonable reading of its
   clause; otherwise it is reported as "depends on reading".
3. **Only Claude.** No other model: no Luna, Codex, NLI or embeddings.
4. **Freeze before test.** Rules, method, mutation operators and gates are
   fixed before the test seed is drawn. At most three recorded method changes
   on dev. The test seed is the hash of the freeze commit.
5. **Blind means offline.** The blind session gets its folder and the MCP
   tools only: no web, no repository.
6. **One version of everything.** No `v2/`, `-old` or copies. Git history is
   the archive.
7. **Tests first.** `pytest -q` and `ruff check .` pass in WSL before every
   commit.
8. **STATUS.md and the task file** are updated in the same commit as the
   work. Commit subjects start with the task ID, e.g. `A1: sweep rule boundaries`.
9. **No ceremony, no AI attribution** in commits or files.
10. **Stop rule.** A task past 1.5× its estimate stops and is reported.

## Locked technical decisions

1. **Oracle:** GnuCOBOL 3.2.0 with `-std=ibm -fbinary-truncate` (IBM
   arithmetic and default TRUNC(STD)). Fixed clock via `COB_CURRENT_DATE` in
   full `YYYYMMDDHHMMSS` form; hundredths of a second stay live. GnuCOBOL is
   never the parser.
2. **Parser:** tree-sitter grammar `yutaro-sakamoto/tree-sitter-cobol` at
   `e99dbdc3d800d5fa2796476efd60af91f6b43d93`, `tree_sitter==0.21.3`. The
   preprocessor runs before every parse and preserves line numbers.
3. **Line numbers** always refer to the original source file.
4. **Corpora:** AWS CardDemo (Apache-2.0) and IBM CBSA (EPL-2.0), pinned in
   `scripts/fetch_corpora.sh`.
5. **Regulations:** RBI Credit and Debit Card Directions 2025 and RBI KYC
   Directions 2025, with the repealed 2022 Master Direction and 2016 KYC
   Master Direction for older versions. PDFs pinned by sha256 in
   `packs/rbi/sources/MANIFEST.json`. A rule backed only by a
   secondary source produces no proven findings.

## Commands

Run everything inside WSL (native Windows GnuCOBOL can hang):

```bash
wsl -d Ubuntu -- bash scripts/wsl_run.sh pytest -q
wsl -d Ubuntu -- bash scripts/wsl_run.sh ruff check .
wsl -d Ubuntu -- bash scripts/wsl_run.sh cobol_archaeologist.cobc data/programs/seed
bash scripts/fetch_corpora.sh
```

From Git Bash, prefix `wsl` with `MSYS_NO_PATHCONV=1`.
