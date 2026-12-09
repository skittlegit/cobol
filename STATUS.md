# Status

Branch `main`: the Claude-only redo. Plan and gates: [docs/plan.md](docs/plan.md).

**Current result:** A9 done. The third-party stratum is CardDemo's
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
A10 method frozen at the commit that sets A10 in progress; its hash is the
test seed. Next: the test draw, the blind sessions and scoring.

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
| A10 | Blind benchmark | in progress: method frozen | 7–9 h | |
| A11 | Fix | todo | 2 h | |
| A12 | Report and README | todo | 3 h | |

## Waiting on the user

- **Any time:** the RBI PDF for RBI/2026-27/29 (27 April 2026), saved into
  `data/regulations/sources/`. Until then the amended 23(5) rule produces no
  proven findings.
- **After A10:** whether `main` becomes the default branch.
