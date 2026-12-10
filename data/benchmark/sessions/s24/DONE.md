# Done

"Ran" counts the distinct inputs used against the 30-run budget per program. "Wrote" counts the entries in `inputs/<PROGRAM>.json`.

| Program | Claim | Ran | Wrote | Result |
|---|---|---|---|---|
| ACTIVAT1 | breaks | 4 | 4 | proven: refused consent after more than 7 working days is never closed (line 28 CONTINUE) |
| BOIDENT2 | breaks | 4 | 4 | proven: 15% threshold, not 10% (line 18) |
| BOIDENT3 | conforms | 4 | 4 | no findings |
| CBACT04C | breaks | 4 | 4 | proven: payments not netted from the interest base (lines 214/465) |
| CBTRN02C | breaks | 3 | 3 | over-limit posted, since validation is replaced by CONTINUE (line 210); finding reported as not proven because consent=false is a binding assumption |
| CICREP1 | breaks | 3 | 4 | proven: blank action within SLA (line 28) |
| CICROLL2 | conforms | 4 | 4 | no findings |
| CLOSPEN1 | breaks | 4 | 4 | proven: penalty per working day, not per calendar day |
| GRVAGE2 | breaks | 3 | 3 | proven: inverted ageing test (line 19) |
| KYCSCHED1 | breaks | 2 | 5 | proven: medium-risk test inverted (line 31); 2 more inputs refused as too wide |
| KYCSY204 | breaks | 3 | 3 | proven: NEW overwrites OVERDUE (lines 27-28) |
| KYCSY207 | breaks | 3 | 3 | proven: inverted SLA test (line 22) |
| KYCSY208 | conforms | 4 | 4 | no findings |
| OVRLIM1 | breaks | 2 | 4 | proven: consent check inverted (line 43); 1 more input refused (decimals) |
| QTP19 | breaks | 4 | 4 | proven: copybook limit 15.00, not 10 |
| REFADJ1 | breaks | 4 | 4 | proven: CONSENT never set (line 24 CONTINUE) |
| TRNVAL1 | conforms | 4 | 4 | no findings; 1 more input refused (too long) |
