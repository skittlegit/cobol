# Status

Branch `main`: the Claude-only redo. Plan and gates: [docs/plan.md](docs/plan.md).

**Current result:** A2 done. The rulebook covers all 21 clause records: 20
executable rules with 47 versions by effective date, plus para 90, which sets
no value of its own. Re-running all of A1 on it changed no verdict. A1 passed
(go): on 11 small seed programs, the mechanical sweep proved 37 of 37
correctly labelled planted violations by GnuCOBOL runs, with no findings on
11 conformant bases or 16 compliant or equivalent mutants. Next: A4, A5.

| ID | Task | State | Est. | Actual |
| --- | --- | --- | --- | --- |
| A0 | Set up `main` | done | 2 h | 2 h |
| A1 | Feasibility check | done (go) | 8–12 h | 5 h |
| A2 | Rulebook | done | 5–7 h | 3 h |
| A3 | Blind second encoding | todo | 6–10 h | |
| A4 | Harness and oracle containment | next | 6–8 h | |
| A5 | Static analysis | todo | 2–3 h | |
| A6 | Mutation operators | todo | 3–4 h | |
| A7 | Detect | todo | 5–6 h | |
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
