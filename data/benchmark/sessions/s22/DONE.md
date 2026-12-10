# Done

"Ran" counts the distinct inputs the tools charged for this program
(30 minus runs left). Inputs the program refused as not fitting its fields
are noted where they happened.

| Program   | Claim    | Inputs ran | Inputs written | Result of testing |
|-----------|----------|-----------:|---------------:|-------------------|
| ACTIVAT1  | conforms | 7 | 7 | no findings |
| BOIDENT3  | conforms | 4 | 5 | no findings (10.001 refused: 2 decimals) |
| CBTRN02C  | conforms | 3 | 3 | no findings; nothing ever posts (fail reason never reset to 0) |
| CKYQUEUE2 | conforms | 4 | 4 | no findings |
| CLOSPEN5  | breaks   | 7 | 6 | proven: penalty 0.00 when delay > 0 (line 27 inverted) |
| GRVAGE1   | breaks   | 7 | 7 | proven: 2027-01-01 -> 2027-02-01 (31 days) not eligible |
| GRVAGE2   | breaks   | 4 | 4 | proven: 31 days open not eligible (line 19 inverted) |
| INTCOMP1  | conforms | 5 | 4 | no findings (overflow inputs refused) |
| INTROLL2  | conforms | 5 | 5 | no findings |
| KYCSY202  | breaks   | 4 | 4 | proven: 8 days, not uploaded, not overdue (line 27) |
| KYCSY206  | conforms | 4 | 4 | no findings |
| LATEFEE2  | breaks   | 5 | 5 | proven: charge levied within 3 days past due (line 21) |
| OVDCHK1   | conforms | 5 | 5 | no findings |
| OVDROUT2  | conforms | 5 | 5 | no findings |
| OVRLIM1   | breaks   | 6 | 6 | no findings: paise inputs refused (integer fields); claim looks wrong |
| REFADJ1   | breaks   | 6 | 6 | proven: cut-off uses the higher of 1% and 5000 (lines 20-21) |
| REFADJ2   | breaks   | 4 | 4 | proven: action left blank when consent is needed (lines 24-25) |

Notes: `notes/BOIDENT3.md`, `notes/CBTRN02C.md`, `notes/INTCOMP1.md`,
`notes/OVRLIM1.md`.
