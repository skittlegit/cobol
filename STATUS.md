# Status

Branch `main`: the Claude-only redo. Plan and gates: [docs/plan.md](docs/plan.md).

**Current result:** A3 done. A blind Claude session encoded all 20 rules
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

Next: A7.

| ID | Task | State | Est. | Actual |
| --- | --- | --- | --- | --- |
| A0 | Set up `main` | done | 2 h | 2 h |
| A1 | Feasibility check | done (go) | 8–12 h | 5 h |
| A2 | Rulebook | done | 5–7 h | 3 h |
| A3 | Blind second encoding | done | 6–10 h | 4.5 h |
| A4 | Harness and oracle containment | done | 6–8 h | 2.5 h |
| A5 | Static analysis | done | 2–3 h | 2.5 h |
| A6 | Mutation operators | done | 3–4 h | 2.5 h |
| A7 | Detect | next | 5–6 h | |
| A8 | Claude's inputs | todo | 4–5 h | |
| A9 | Third-party stratum | todo | 6–10 h | |
| A10 | Blind benchmark | todo | 7–9 h | |
| A11 | Fix | todo | 2 h | |
| A12 | Report and README | todo | 3 h | |

## Waiting on the user

- **Before A10's test run:** approval of the gates in `docs/plan.md`.
- **Any time:** the RBI PDF for RBI/2026-27/29 (27 April 2026), saved into
  `data/regulations/sources/`. Until then the amended 23(5) rule produces no
  proven findings.
- **After A10:** whether `main` becomes the default branch.
