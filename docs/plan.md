# Plan

## Goal

Find where COBOL banking code has drifted from the RBI regulations it was
built to satisfy, and prove each finding by running the program under
GnuCOBOL. Claude does all the work. GnuCOBOL and an executable rulebook decide
every verdict.

**Core rule:** a finding is a concrete input on which the program breaks a
rule. Claude chooses the input. The rulebook computes what the clause
requires. The GnuCOBOL run shows what the program does. Claude never writes a
finding's expected outcome.

The research review behind this plan is [research/plan-review.md](research/plan-review.md).

## Drift classes

| Class | Meaning |
| --- | --- |
| D1 | Stale threshold: a value the regulation has since changed |
| D2 | Missing check: the outcome does not depend on a condition the clause requires |
| D3 | Contradiction: two parts of the code enforce incompatible versions |
| D4 | Stale reference data: a table or list out of date |
| D5 | Boundary error: right value, wrong comparison at the edge |
| D6 | Dead compliance code: the check exists but can never run |
| D7 | Conformant |

The class is worked out from the evidence (the failing input, its boundary
pair, reachability and dependence), never asserted.

## How a finding is made

1. **Rulebook.** Each clause is a Python rule built from a template over its
   typed values (days, multiplier, set, required condition, composite). Each
   rule cites its paragraph, carries its versions by effective date (2022
   Master Direction, 2025 Directions, the April 2026 amendment of 23(5)) and
   encodes every reasonable reading.
2. **Binding.** Rule quantities are tied to program fields, suggested by
   static analysis, cited by line, and checked by sanity runs.
3. **Sweep.** Rule boundaries, constants found in the code, and
   coverage-guided search from `-ftraceall` traces.
4. **Claude's inputs.** Targeted inputs for paragraphs and rules the sweep did
   not reach.
5. **Proof.** A run that breaks every reading of the rule, replayed three
   times in a fresh directory, which reaches the governing paragraph, from an
   input that passes the program's own input validation. The failing input is
   shrunk and shown next to the nearest passing input.

## Tasks

Phase 1 ends at a stop point: if the feasibility check fails, the project
stops there, at roughly 10–14 hours in.

| ID | Task | Done when | Est. |
| --- | --- | --- | --- |
| A0 | Set up `main` | Tests and lint pass; every carried program compiles or its failure is listed | 2 h |
| A1 | Feasibility check | Planted drift in about 10 programs (seed and CardDemo batch) found by runs, sweep alone vs sweep plus Claude measured; go or stop agreed with the user | 8–12 h |
| A2 | Rulebook | The 21 clauses as rules from templates, every reading, versions, structural checks, all rule tests pass, frozen | 5–7 h |
| A3 | Blind second encoding | A separate Claude session encodes the 21 clauses from clause text alone; every disagreement resolved or the rule is blocked | 6–10 h |
| A4 | Harness and oracle containment | Files (sequential and indexed), traces, subprogram linking, path-hit check, input validation, data-only inputs, 3× replay, program hashes | 6–8 h |
| A5 | Static analysis | Trimmed to reachability, dependence, constants, binding suggestions; agrees with traces | 2–3 h |
| A6 | Mutation operators | Committed before detection exists | 3–4 h |
| A7 | Detect | Bind, sweep, prove, classify on all seed programs | 5–6 h |
| A8 | Claude's inputs | Method written down; coverage before and after; equal-budget comparison with the sweep | 4–5 h |
| A9 | Third-party stratum | CardDemo, CBSA and IBM sample batch programs bound and mutated as a separate stratum | 6–10 h |
| A10 | Blind benchmark | Gates evaluated once on the test seed; result recorded either way | 7–9 h |
| A11 | Fix | Patches for proven findings pass the patch gate, or failures recorded | 2 h |
| A12 | Report and README | Generated; regulation coverage from a chapter-level triage; a test checks the report is current | 3 h |
| A13 | Conformant programs, again | The A10 conformant-programs gate run once more, blind, on a new seed: programs with no defect known at the freeze plus the A11 patches; result recorded either way | 3 h |
| A14 | Drift planted by the user | The user plants defects in a kit of A13's programs; A13's blind sessions on the copies; detection before labels; two gates (false alarms, recall ≥ 0.60); result recorded either way | 4 h |
| A15 | Contradiction drift and the bypass proof | A D3 operator (CON) and a census of its sites; a bypass of the governing paragraph proves a finding when the previous version runs it; three gates; result recorded either way | 4 h |
| A16 | Drift in programs with a defect | Failing inputs left out one by one, labels judged on the same input; a census of drift in the 33 seed programs with a real defect; two gates; result recorded either way | 3 h |
| A17 | Rulebook growth, scoped | Paragraph-level pass over the chapters with computed decisions; candidates, costs and a recommended first scope; then the minimal scope: 3 rules encoded twice (once blind), 9 programs with a key committed first, A7's detection once | 2 h + 1 day |
| A18 | The mainframe check | Chosen runs of every bound ACCEPT/DISPLAY program replayed under IBM Enterprise COBOL on z/OS; outputs compared case by case; result recorded either way | 2 h |
| A19 | Drift classes for date rules, and the KYC accounts rules | An edge-based D1/D5 classifier for rules that declare edges, frozen with six KYC account rules (encoded twice, once blind) and nineteen programs with a key; detection and classification once; result recorded either way | 1 day |

**Order:** A0 → A1 → (A2, A4, A5) → A3 → A6 → A7 → A8 → A9 → A10 → (A11, A12).
A6 is committed before A7 starts. **Total:** about 60–80 hours.

**Deferred** (not before the A10 result): growing the rulebook past 21
clauses, seeded rule errors, a KLEE input-generation spike, a D7
completeness claim, SMT checking, Catala, metamorphic testing.

## Gates

Approved by the user on 2026-12-10, with the three method changes below,
before the A10 test seed was drawn. They never change after.

| Gate | Required |
| --- | --- |
| Findings that reproduce three times from their command in a fresh directory | 100% |
| Findings on benign edits (at least 100) | 0 |
| Findings on conformant programs not explained by a proven real defect | 0 |
| Proven findings on mutants that break no reading, or only some readings | 0 |
| Recall on violating mutants, overall | ≥ 0.80, and 95% exact lower bound ≥ 0.70 |
| Recall per class, for each class with at least 30 violating mutants in the test sample | ≥ 0.70 |
| Sweep plus Claude vs sweep alone, equal run budget | Exact McNemar p < 0.05 |
| Third-party stratum: every violating site (18, A9) | Recall ≥ 0.60 and 0 unexplained findings |
| Rules from secondary sources only, or where the two encodings disagree | Produce no proven findings |

A drift mutant is **violating** when some input in its label set breaks
every reading of the rule on the mutant and not on its base. The label set
is the sweep's inputs, Claude's, and 2,000 random inputs seeded by the
mutant's id; the rulebook decides, never Claude. A mutant that changes what
the program prints but breaks no reading, or only some, is a conformant
change: it must draw no proven finding.

The test seed is the hash of the freeze commit. Dev uses a fixed seed, with at
most three recorded method changes before the freeze:

1. **A8, recall label** (proposed with the gates). The gates first counted
   recall on *observable* mutants, those whose outputs differ from their
   base on some input. On dev, all 68 observable mutants that both arms
   missed broke no reading of the rule, or only some, on 2,000 more random
   inputs. Every mutant that broke every reading was found (117 of 117).
   Recall is restated on violating mutants, and conformant changes gained
   their own gate.
2. **A9, stratum size** (proposed with the gates). The stratum gate asked
   for at least 30 mutants. The two bindable CardDemo programs give 750
   drift sites, of which 42 show through their bindings and 18 are
   violating; there are no more to draw. The stratum is scored as a census
   of the 18, with no sample. Its 24 conformant changes count toward the
   conformant-change gate.
3. **A9, per-class recall and change events** (approved with the gates).
   A mutant's class is its operator's first class: ROR and THRU D5, CR and
   AOR D1, SDL, NEG and LOR D2, VTE D4, FLAG D6. No operator gives D3, and
   VTE has 19 sites in the whole seed, so per-class recall is gated only
   for classes with at least 30 violating mutants in the test sample; the
   rest are reported with exact intervals. The six encoded RBI change
   events give 2 instances in the bound programs, not 20, so they are
   scored and reported, not gated.

**A13 (added on 2026-12-10, after A10, at the user's request).** A10 failed
the conformant-programs gate on a real defect no task knew before
(CBTRN02C). A13 runs that one gate again on a new seed, with every defect
known at its freeze and the 34 A11 patches added as cases. The gate itself
is unchanged. The other gates keep their A10 result. The equal-budget
McNemar gate is not rerun: a power test with no Claude input found 2
planted defects that get past the sweep and random inputs, where p < 0.05
needs at least 6 (`docs/tasks/A13.md`).

**A14 and A15 (added on 2026-12-10, at the user's request).** A14 tests
the method on defects a person planted, not Claude (`docs/tasks/A14.md`).
A15 adds a D3 operator, which A6 lacked, and one method change: a run that
skips the governing paragraph proves a finding when a previous version of
the program reaches that paragraph on the same input and holds there. The
change answers the five stratum sites A10 missed. Its stratum number is
post hoc and reported; A10's frozen scoring is unchanged
(`docs/tasks/A15.md`).

**Reported, not gated:** read-only claims that turned out false once they had
to be proven (scored on the same labels); recall on observable mutants
and with unobservable mutants included; recall per class below 30 violating
mutants; real RBI change events (every instance, flagged under the version
in force and not under the version written for); dialect-sensitive findings; line agreement; coverage.

## Risks

| Risk | Fix | What's left |
| --- | --- | --- |
| A wrong rule or binding produces a "proven" false finding | Every reading encoded; property, version-diff, citation and structural tests; blind second encoding; binding sanity runs; boundary pairs; real-code findings shown separately | A shared misreading in both encodings |
| Claude writes both the mutations and the detection | Standard operators committed first; random positions; real RBI change events; third-party stratum; offline blind run | Cannot be removed; the report says so |
| The oracle accepts a meaningless run | Path-hit check; input validation; data-only inputs; 3× replay; hashes | Small |
| GnuCOBOL vs IBM mainframe arithmetic | `-std=ibm -fbinary-truncate`, flags recorded per finding, dialect rerun | Behaviour only a mainframe shows |
| Rules that cannot be checked by running code | Triage categories; consent-style rules by field flipping or slicing | Disclosures and policies, counted in coverage |
| 23(5) amendment seen only in secondary copies | Encoded but blocked from proven findings until the RBI PDF is pinned | None once pinned |
| Overrun | A task past 1.5× its estimate stops and is reported | None |

## Branch

`main` is an orphan branch; `master` stays frozen at v2.0.0. If the A10 gates
pass, including the third-party stratum, `main` is proposed as the default
branch with a protection ruleset. That happens only when the user says so.
