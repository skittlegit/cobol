# Status

Branch `main`: the Claude-only redo. Plan and gates: [docs/plan.md](docs/plan.md).

**Current result:** A0 done. Next: A1, the feasibility check. The project
stops after A1 if runs cannot catch planted drift.

| ID | Task | State | Est. | Actual |
| --- | --- | --- | --- | --- |
| A0 | Set up `main` | done | 2 h | 2 h |
| A1 | Feasibility check | next | 8–12 h | |
| A2 | Rulebook | todo | 5–7 h | |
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
