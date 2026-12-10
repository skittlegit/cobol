# Done

"Ran" counts the distinct inputs the tools accepted. Inputs refused for overflowing a field are not counted (they are noted in brackets).

| Program   | Claim    | Ran | Written | Result |
|-----------|----------|-----|---------|--------|
| BOIDENT3  | conforms | 3 (+1 refused) | 5 | no findings |
| CBACT04C  | breaks   | 5 | 7 | proven: payments do not reduce the interest base (12.48 > 7.50) |
| CBTRN02C  | breaks   | 3 | 4 | proven: inverted limit test posts over-limit transaction |
| CICROLL2  | conforms | 2 (+1 refused) | 3 | no findings |
| KYCSCHED1 | conforms | 2 (+2 refused) | 4 | no findings |
| KYCSY203  | conforms | 2 (+2 refused) | 3 | no findings |
| KYCSY204  | breaks   | 3 | 4 | proven: day 8 not flagged overdue |
| KYCSY206  | conforms | 4 | 4 | no findings |
| KYCSY207  | conforms | 3 | 3 | no findings |
| OVDROUT2  | breaks   | 1 | 1 | proven: Aadhaar possession proof not accepted |
| OVRLIM1   | conforms | 3 | 3 | no findings (never posts) |
| REFADJ1   | conforms | 5 | 5 | no findings |
| REFADJ2   | breaks   | 5 | 5 | proven: cutoff uses max instead of min |
| SCRNGATE1 | conforms | 3 | 3 | no findings |
| T6R3C     | conforms | 2 (+1 refused) | 2 | no findings |
| TPPA03    | breaks   | 3 | 4 | proven: 15% threshold instead of 10% |
| TRNVAL1   | breaks   | 3 | 3 | proven: posts only when over the limit |
