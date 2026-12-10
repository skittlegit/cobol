# Done

"Ran" is distinct inputs the tools accepted (30 minus runs left). Inputs the bench refused as not fitting the program's fields are not counted. "Wrote" is the number of entries in `inputs/<PROGRAM>.json`.

| Program   | Claim    | Proven finding | Ran | Wrote |
|-----------|----------|----------------|-----|-------|
| ACTIVAT1  | conforms | none           | 5   | 5     |
| BOIDENT2  | conforms | none           | 5   | 5     |
| CBACT04C  | breaks   | yes: payments not netted from the interest base (lines 214, 464-465) | 4 | 4 |
| CBTRN02C  | conforms | none (line 211 tests reason = 1, so nothing ever posts) | 4 | 4 |
| INTROLL2  | conforms | none (interest branch unreachable, interest always 0) | 3 | 3 |
| KYCSCHED1 | breaks   | yes: low risk never due (line 36 CONTINUE) | 5 | 5 |
| KYCSY201  | breaks   | yes: SLA test inverted (line 22) | 4 | 4 |
| KYCSY204  | conforms | none           | 3   | 3     |
| KYCSY205  | breaks   | yes: SLA test inverted (line 22) | 4 | 4 |
| KYCSYNC2  | conforms | none           | 3   | 3     |
| LATEFEE2  | conforms | none           | 3   | 3     |
| NOTICE1   | breaks   | yes: notice test inverted (line 16) | 4 | 4 |
| OVDROUT2  | breaks   | yes: passport missing from VALID-OVD2 (OVDREG2.cpy line 3) | 4 | 4 |
| OVRLIM1   | conforms | none (3000-POST never performed, nothing posts) | 4 | 4 |
| REFADJ2   | conforms | none           | 4   | 4     |
| T6BO04    | breaks   | yes: old 15% threshold, profit share ignored (line 17) | 5 | 5 |
| TRNVAL1   | conforms | none           | 4   | 4     |

Each claim was written before its program's first run, and every "breaks" claim was confirmed by a proven finding. Details per program are in `notes/`.
