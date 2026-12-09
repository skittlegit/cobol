# Status

Branch `main`: the Claude-only redo. Plan and gates: [docs/plan.md](docs/plan.md).

**Current result:** A1 passed (go). On 11 small seed programs, the
mechanical sweep proved 37 of 37 correctly labelled planted violations by
GnuCOBOL runs, with no findings on 11 conformant bases or 16 compliant or
equivalent mutants, and all 4 curated drift cases came out as expected.
Claude's own inputs added nothing on programs this small. Next: A2, A4, A5.

| ID | Task | State | Est. | Actual |
| --- | --- | --- | --- | --- |
| A0 | Set up `main` | done | 2 h | 2 h |
| A1 | Feasibility check | done (go) | 8–12 h | 5 h |
| A2 | Rulebook | next | 5–7 h | |
| A3 | Blind second encoding | todo | 6–10 h | |
| A4 | Harness and oracle containment | todo | 6–8 h | |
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
