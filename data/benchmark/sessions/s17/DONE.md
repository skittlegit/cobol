# Done

"Ran" counts distinct inputs sent to run/prove. Inputs the harness refused because they don't fit the program's fields are shown in brackets. "Wrote" counts entries in `inputs/<PROGRAM>.json`.

| Program | Claim | Result | Ran | Wrote |
|---|---|---|---|---|
| ACTIVAT1 | conforms | no findings | 5 | 5 |
| ACTRECON2 | breaks (line 19) | proven: day 31, consent not sought | 3 | 3 |
| BOIDENT2 | breaks (line 27) | proven: BO test never performed | 3 | 3 |
| BOIDENT3 | breaks (line 29) | proven: 15% threshold for partnerships | 4 | 4 |
| CBTRN02C | breaks (lines 187, 403, 407) | proven: WS-TEMP-BAL truncation posts >= 1e9 over-limit | 5 | 5 |
| CICROLL2 | breaks (line 17) | proven: dispute test inverted | 4 | 4 |
| CKYQUEUE2 | conforms | no findings | 4 (1 refused) | 3 |
| INTROLL2 | conforms | no findings | 6 (1 refused) | 5 |
| KYCSY201 | conforms | no findings | 4 | 4 |
| KYCSY203 | breaks (lines 22-23) | proven: OVERDUE never set | 4 | 4 |
| KYCSY206 | conforms | no findings | 4 | 4 |
| LATEFEE2 | conforms | no findings | 6 (1 refused) | 5 |
| OVRLIM1 | breaks (lines 10, 11, 42) | not proven: fractional amounts refused by harness; integer logic correct | 7 (2 refused) | 5 |
| REFADJ1 | conforms | no findings | 6 (1 refused) | 5 |
| REFADJ2 | breaks (WSCUTOFF cap 5001; lines 21-22) | proven: refund 5000.50 on limit 500100 adjusted without consent | 5 | 5 |
| T6BO03 | breaks (line 17) | proven: 15% threshold | 4 | 4 |
| T6R3C | conforms | no findings | 6 (1 refused) | 5 |
