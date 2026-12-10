# Done

"Ran" counts distinct inputs the tools accepted and ran. Inputs the tools refused as not fitting the
program's fields are listed separately and were not counted.

| Program   | Claim    | Inputs ran | Inputs written | Proven finding |
|-----------|----------|-----------:|---------------:|----------------|
| ACTRECON2 | conforms | 4  | 4  | none |
| BOIDENT3  | breaks   | 5  | 5  | yes: 10.01% capital, not BO (line 29 tests > 10.01) |
| CBACT04C  | conforms | 3  | 3  | none (line 214 inverted rate test gives zero interest; see notes) |
| CBTRN02C  | conforms | 3  | 3  | none (line 202 loop never runs, so nothing posts; see notes) |
| CICROLL2  | conforms | 4  | 4  | none |
| CLOSPEN5  | breaks   | 4  | 4  | yes: penalty 0.00 when Rs 500/day is owed (2000-PENALTY never performed) |
| INTCOMP1  | conforms | 4  | 4  | none (2 refused: sum overflow) |
| INTROLL2  | conforms | 3  | 3  | none (1 refused) |
| KYCSY202  | breaks   | 5  | 5  | yes: 8 days, not uploaded, reported in SLA (inverted test, line 22) |
| KYCSY206  | breaks   | 4  | 4  | yes: >7 days leaves the status blank (line 23 CONTINUE) |
| KYCSYNC2  | conforms | 3  | 3  | none (1 refused: 10003 days) |
| OVDCHK1   | conforms | 10 | 10 | none |
| OVRLIM1   | breaks   | 5  | 5  | none: the claimed paise truncation can't be run (tool refuses decimals); see notes |
| REFADJ1   | conforms | 4  | 4  | none (1 refused) |
| REFADJ2   | conforms | 5  | 5  | none |
| SCRNGATE1 | conforms | 4  | 4  | none |
| TPPA01    | breaks   | 5  | 5  | yes: 10.01% not BO (copybook threshold 15.00) |
