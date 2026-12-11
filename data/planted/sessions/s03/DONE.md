# Done

"Ran" counts the distinct inputs charged against the 30-input budget, including inputs the bench refused as not fitting the program's fields. "Wrote" is the length of `inputs/<PROGRAM>.json`.

| Program   | Claim    | Ran | Wrote | Proven findings |
|-----------|----------|-----|-------|-----------------|
| ACTIVAT1  | conforms | 5   | 9     | 0 |
| CICREP1   | conforms | 4   | 6     | 0 |
| CLOSPEN3  | conforms | 4   | 6     | 0 |
| CLSRUN7   | conforms | 4   | 6     | 0 |
| KYCSYNC2  | conforms | 4   | 6     | 0 |
| OVDCHK1   | conforms | 7   | 10    | 0 |
| OVRLIM1   | breaks   | 5 (+5 refused, with decimals) | 7 | 0 |
| QTP22     | conforms | 4 (+1 refused) | 6 | 0 |
| REFADJ2   | conforms | 5 (+1 refused) | 8 | 0 |
| SCRNGATE1 | conforms | 4   | 4     | 0 |
| T6BO02    | conforms | 4   | 5     | 0 |
| T6BO03    | conforms | 4   | 5     | 0 |
| T6CL01    | conforms | 4   | 5     | 0 |
| T6CL02    | unsure   | 5   | 5     | 0 (2 abends at elapsed 99) |
| T6CL03    | conforms | 4   | 5     | 0 |
| T6CL05    | unsure   | 5   | 5     | 0 (2 abends at elapsed 99) |
| T6R4E     | conforms | 4   | 5     | 0 |

No run produced a proven finding. My OVRLIM1 `breaks` claim depended on paise amounts, which the bench won't feed to its integer fields; see `notes/OVRLIM1.md`. T6CL02 and T6CL05 abend at elapsed 99 because a PIC 9(2) loop index wraps; the rulebook doesn't count an abend as a finding.
