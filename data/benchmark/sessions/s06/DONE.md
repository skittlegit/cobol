# Done

"Ran" counts the distinct inputs the tools accepted and counted against the
30-run budget. Inputs the tool refused as not fitting the program's fields
are shown separately and are not in the inputs files.

| Program   | Claim    | Ran | Refused | Written | Outcome |
|-----------|----------|-----|---------|---------|---------|
| ACTIVAT1  | breaks   | 5   | 0       | 5       | Proven: never seeks OTP consent past day 30 (action blank) |
| BOIDENT2  | breaks   | 5   | 0       | 5       | Proven: is_bo never set to Y (CONTINUE at line 34) |
| BOIDENT3  | conforms | 6   | 0       | 6       | No findings (P branch > 10.00 on max share) |
| CBTRN02C  | breaks   | 3   | 0       | 3       | Over-limit transactions post (inverted test at line 372); finding reported but `proven: false`, since consent is a binding assumption |
| CICREP1   | conforms | 5   | 0       | 5       | No findings |
| CICROLL2  | conforms | 5   | 0       | 5       | No findings |
| CKYQUEUE2 | breaks   | 4   | 0       | 4       | Proven: route paragraph never performed, always PENDING |
| INTROLL2  | conforms | 6   | 3       | 6       | No findings; overflow inputs refused |
| KYCSY201  | breaks   | 4   | 0       | 4       | Proven: SLA comparison inverted (< 7 = OVERDUE) |
| KYCSY206  | breaks   | 5   | 0       | 5       | Proven: inverted NEW override hides OVERDUE |
| KYCSY207  | breaks   | 4   | 0       | 4       | Proven: > 7 days does CONTINUE, status blank |
| KYCSYNC2  | conforms | 3   | 1       | 3       | No findings |
| OVRLIM1   | breaks   | 5   | 2       | 5       | No findings: the paise-truncation claim cannot be tested (tool refuses decimals for 9(7)); the claim looks wrong for testable inputs |
| REFADJ1   | breaks   | 6   | 0       | 6       | Proven: cut-off uses 2% instead of 1% |
| REFADJ2   | conforms | 7   | 1       | 7       | No findings |
| T6BO01    | breaks   | 5   | 0       | 5       | Proven: 15% threshold, profit share ignored |
| TRNVAL1   | conforms | 5   | 0       | 5       | No findings |

Notes are in `notes/` for CBTRN02C, INTROLL2, KYCSYNC2 and OVRLIM1.
