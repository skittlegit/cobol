# Status

Branch `main`: the Claude-only redo. Plan and gates: [docs/plan.md](docs/plan.md).

**Current result:** A24 and A25 done: an agent stood in for the expert, and its
changes to ten rules are made. No finding moved, and all 110 Regulation Z cases
are right. No person has approved a rule (`docs/tasks/A25.md`).

A21 and A22 done: a user's regulation becomes a pack.
On the RBI Directions the pipeline finds 29 of 30 known clauses but fails the
other three bars: 22 of 58 encodings match our rulebook on every point, partly
because the two ask different questions (`docs/tasks/A21.md`). On US
Regulation Z, against the regulator's own examples, 105 of 110 cases are right
before review (`docs/tasks/A22.md`). Both encodings share all five mistakes, so
a person must still approve every rule.

A20 done: the RBI rules load from a pack. A19 done. Six KYC account rules (25(3), 25(4), 25(6),
28(1), 28(4)(v), 42(2)), each encoded twice, bring coverage to 30 of 755
paragraphs. A new classifier reads D1 and D5 from where a date period's edge
falls. On nineteen new programs, all 13 with a defect are found, none of the
6 without one has a finding, and 10 of 13 get the intended class (A17: 0 of
6). One miss came from a gap in the static dependence through REDEFINES;
with that fixed after the run, 11 of 13 (post hoc) (`docs/tasks/A19.md`).

A17 done for the minimal scope. Three new rules (KYC
65(2), KYC 67, card 79), each encoded twice (the second time blind), bring
coverage to 24 of 755 paragraphs. On nine new programs, all 6 written with
a defect are found and none of the 3 without one has a finding. The drift
class is wrong on all 6: the classifier has no evidence for date rules
(`docs/tasks/A17.md`). A18 has packaged the mainframe check, 1646 cases
from 95 programs; it waits on a z/OS run.

A16 done. Drift planted in the 33 programs with a real
defect is found on 212 of 212 violating sites. The false-alarm gate fails:
3 conformant changes in LATEFEE1 carried its own invariance defect. That
is fixed after the run, post hoc (`docs/tasks/A16.md`). A17 scopes the
next rules.

A15 done, all three gates pass. The new D3 operator
(CON) is found on 8 of 11 violating sites, with no false alarms. The bypass
proof finds all 18 violating stratum sites (13 before), post hoc, with no
finding on 24 conformant changes (`docs/tasks/A15.md`). A14's first run found
the kit unchanged (the user's edits never reached it); it still caught a
hang at 99 days in two A11 patches, now fixed.

A13 done: the conformant-programs gate, rerun blind on
a new seed, **passes**: no proven finding on 68 programs (34 with no known
defect, 34 A11 patches). With it, 8 of A10's 9 gates pass on their last
run. McNemar stays failed: a power test found at most 2 planted defects
that get past the sweep and random inputs, and p < 0.05 needs 6
(`docs/tasks/A13.md`).

A0–A13 and A15 are done. The report is
[docs/report.md](docs/report.md), generated from the committed results.
It has 36 proven findings on 35 unmodified programs, 7 of 9 benchmark gates
passed, and 21 of 755 paragraphs encoded.

A11 done: all 35 programs with a proven real
defect are patched, and every patch passes the patch gate. On every gate
input the rule now holds, and no output the rule already accepted changes.
CBACT04C, first recorded unpatched, now has a per-account interest cap, and since 2026-12-27 its patch also closes off the last account. Detail: `docs/tasks/A11.md`, `data/fix/results.md`.

A10 done: the gates were evaluated once on the test
seed (freeze commit `d9a9539c`). **Seven of nine pass; two fail.**

| Gate | Result | Pass |
| --- | --- | --- |
| Findings reproduce 3x in a fresh directory | 177 of 177 | yes |
| Findings on 100 benign edits | 0 | yes |
| Findings on programs with no known defect | 1: CardDemo CBTRN02C | **no** |
| Proven findings on non-violating mutants | 0 of 103 | yes |
| Recall on violating drift | 126 of 126 = 1.00 (95% lower bound 0.97) | yes |
| Per class (only D2 has 30 or more) | D2 69 of 69 | yes |
| Sweep + Claude vs sweep + random, equal budget | both find all 126; p = 1.0 | **no** |
| Third-party stratum | 13 of 18 = 0.72, 0 unexplained | yes |
| Secondary or disputed rules | 0 proven | yes |

- **The CBTRN02C failure is a real defect** the blind session found and
  claimed before running anything. `WS-TEMP-BAL` is `S9(09)V99`, computed
  from `S9(10)V99` account fields with no SIZE ERROR. So a projected balance
  of 1,000,000,000.00 or more loses its top digit and passes the
  credit-limit check. The gate as frozen counted only defects known before
  A10 as explained, so it fails. It is not a false alarm.
- **Claude's inputs added nothing on planted drift:** the sweep alone finds
  every violating mutant. Claude's inputs mattered only on real programs:
  T6BO05 and CBTRN02C are found with them and missed without.
- **Read-only claims vs proof:** 200 claims of "breaks"; proof kept none of
  the 19 that were wrong (4 benign, 10 conformant changes, 5 equivalent).
  Line agreement: 138 of 145.
- 26 sessions (Opus, offline, MCP tools only) cost $62.11. The usage limit
  cut off 15 of them; each was rerun from a clean folder.

Results: `data/benchmark/results.md`; method and detail: `docs/tasks/A10.md`.

A9 done. The third-party stratum is CardDemo's
CBTRN02C and CBACT04C, bound through their files. CBSA's pinned commit holds
no programs.
- CBTRN02C keeps the credit limit: no finding in 585 runs.
- CBACT04C has a real defect. Payment categories carry a 0% rate, so a
  payment never reduces the interest on purchases. Proven: 0.99 outstanding
  and a 400.00 payment still draw 0.01.
- The A6 operators give 750 sites. 42 show through the bindings; the
  rulebook labels 18 of those violating and 24 conformant changes.
  Detection has not run on any of them.

Fewer than 30 violating sites exist, so the stratum gate becomes a census of
all 18 (method change 2 of 3). Every runner now goes through a binding's
interface, and A7's 67 results are unchanged. 69 of the 126 programs are
bound; the other 57 have recorded reasons.

A8 done. A separate Claude session (Opus, offline,
$4.35) wrote 743 inputs for the 67 bound programs:
- They reach no statement the sweep missed (605 of 612 run; the seven left
  cannot run under their bindings).
- They add one proven finding: T6BO05, which the sweep missed.
- With an equal run budget on 185 observable dev mutants, they find 117 and
  random inputs 115. The arms differ on two mutants, so exact McNemar p = 0.5:
  no difference.
- All 68 mutants both arms missed change outputs within the rule, or break
  only some readings. Every mutant that breaks every reading was found (117
  of 117).

So the recall gate is restated on *violating* mutants (method change 1 of 3,
in `docs/plan.md`). It goes to the gate review before A10.

A7 done. Every one of the 126 seed and temporal
programs is either bound (67) or has a recorded reason it is not (59). The
sweep proves 33 findings on 32 unmodified programs, and every one is a real
defect with a class from the evidence:
- 17 programs still use the 15% beneficial-owner threshold (D1);
- 9 pay the closure penalty per working day, not per calendar day (D1);
- 3 never pay it (two D6, one D1 with weak evidence);
- GRVAGE1 counts a calendar month, not 30 days (D1);
- T6BO02 and LATEFEE1 miss a required input (D2).

Five problems surfaced and were fixed:
- GnuCOBOL's `-std=ibm` arithmetic computes `500 * (D - 7)` as 0. A finding
  must now also hold with full-precision intermediates.
- Called programs were not linked in proofs.
- Two static-analysis gaps.
- A card-activation validity gap that gave one false finding.

The sweep misses one drifted program (T6BO05); Claude's inputs in A8 find it.

A3 done. A blind Claude session encoded all 20 rules
from the clause text alone, and a second session re-ran two rules whose
sources the first packet got wrong. The comparison showed 46 disagreements.
Nine changed our rulebook, including two places where ours was stricter than
a reasonable reading. Now no input makes ours break every reading where the
blind rulebook does not, and the 26 differences left are resolved with
reasons. Re-run on the changed rulebook, A1 finds 36 of 38 planted
violations. It also finds 6 cases A1 labelled compliant: 5 are
per-working-day penalty programs that drifted with the 2024 change to
"per calendar day", and 1 rests on a reading A3 dropped.

A6: nine drift operators, seven benign edits and six real RBI change events
are written and tested, before detection exists. They find 2,478 drift
sites and 5,221 benign sites in the seed; nothing is generated yet.

A5: static analysis gives reachability (with
conditions decided by constants), dependence, constants and binding
suggestions. It agrees with GnuCOBOL traces on every program and on over
10,000 sweep runs.

A4: the harness runs every seed program and 7 of CardDemo's 11 batch
programs on their shipped data. The other 4 need z/OS or an assembler
routine, or have a defect GnuCOBOL refuses. Every finding passes containment
checks.

A2: 20 rules in 47 versions, and A1 re-run on them with no verdict changed.

A1 passed (go): the sweep proved 37 of 37 planted violations by GnuCOBOL
runs, with no false findings.

Gates approved on 2026-12-10 (three method changes, in `docs/plan.md`).
A10 evaluated them once: 7 of 9 pass. A11 patched all 35 defects.
A12 wrote the report and README. A13 reran the conformant-programs gate:
it passes. A14's first run found the kit unchanged. A15 (D3 and
the bypass proof) passes all three gates.

| ID | Task | State | Est. | Actual |
| --- | --- | --- | --- | --- |
| A0 | Set up `main` | done | 2 h | 2 h |
| A1 | Feasibility check | done (go) | 8–12 h | 5 h |
| A2 | Rulebook | done | 5–7 h | 3 h |
| A3 | Blind second encoding | done | 6–10 h | 4.5 h |
| A4 | Harness and oracle containment | done | 6–8 h | 2.5 h |
| A5 | Static analysis | done | 2–3 h | 2.5 h |
| A6 | Mutation operators | done | 3–4 h | 2.5 h |
| A7 | Detect | done | 5–6 h | 5 h |
| A8 | Claude's inputs | done | 4–5 h | 4 h |
| A9 | Third-party stratum | done | 6–10 h | 5 h |
| A10 | Blind benchmark | done (7 of 9 gates pass) | 7–9 h | 6 h |
| A11 | Fix | done (35 of 35 patched) | 2 h | 4 h |
| A12 | Report and README | done | 3 h | 2 h |
| A13 | Conformant programs, again | done (gate passes) | 3 h | 3 h |
| A14 | Drift planted by the user | first run void (kit unchanged); waiting on the user | 4 h | 3 h so far |
| A15 | Contradiction drift and the bypass proof | done (3 of 3 gates pass) | 4 h | 3.5 h |
| A16 | Drift in programs with a defect | done (1 of 2 gates pass) | 3 h | 3 h |
| A17 | Rulebook growth, scoped | done, minimal scope (6 of 6 found, no false alarm, 0 of 6 classed as intended) | 2 h + 1 day | 4.5 h |
| A18 | The mainframe check | package built (95 programs, 1646 cases); waiting on a z/OS run | 2 h | 2 h |
| A19 | Drift classes for date rules, KYC accounts rules | done (13 of 13 found, no false alarm, 10 of 13 classed as intended) | 1 day | 5 h |
| A20 | Regulation packs (cobcrab's H3) | done (97 programs detected again, no result changed) | 5 h | 1.5 h |
| A21 | From a document to a pack (cobcrab's H4) | done (1 of 4 bars passes) | see cobcrab's plan | |
| A22 | A second regulator, US Regulation Z (cobcrab's H5) | done (105 of 110 cases before review; the after-review bar waits on a person) | see cobcrab's plan | |
| A23 | Claude's review of both packs (not an approval) | done (5 RBI definitions corrected, no result changed; 10 questions left for an expert) | 2 h | |
| A24 | An agent as the expert (not an approval) | done (ten questions answered: 3 rules right, 7 to change, changed in A25; the CardDemo interest finding stands) | 1 h | 1 h |
| A25 | The expert's changes (not an approval) | done (3 RBI and 4 Regulation Z rules changed; no finding moved; 110 of 110 Regulation Z cases) | | |

## Waiting on the user

- **Approval:** no person has approved any rule. An agent answered A23's ten
  questions (A24) and its changes are made (A25), which is not the same.
- **A22:** the after-review bar. Read `packs/regz/review.md`, then settle,
  correct or approve its rules.
- **A14:** the kit at `C:\Users\deepa\Downloads\cobol-planted` is
  byte-identical to the export, so the planted defects never reached it.
  Plant them in that folder (or say where the edited copies are), keep the
  key outside it, and say "planted, done" again.
- **Any time:** the RBI PDF for RBI/2026-27/29 (27 April 2026), saved into
  `packs/rbi/sources/`. Until then the amended 23(5) rule produces no
  proven findings.
- **After A10:** whether `main` becomes the default branch. The plan proposes
  it only if every gate passes. After A13, 8 of 9 pass; McNemar cannot pass
  on these programs.
