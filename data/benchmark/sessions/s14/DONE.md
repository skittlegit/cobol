# Done

"Ran" counts the distinct inputs the tools accepted and counted against the 30-input budget. Inputs the harness refused because they did not fit a field are listed separately and did not count.

| Program | Claim | Proven finding | Ran | Refused | Written |
|---|---|---|---|---|---|
| ACTIVAT1 | conforms | none | 7 | 2 | 7 |
| BOIDENT2 | breaks (line 31) | yes: capital 10.01 / profit 0 is not flagged as BO | 6 | 0 | 6 |
| CBACT04C | conforms (dead loop, lines 137/188) | none (interest is always 0) | 2 | 0 | 2 |
| CBTRN02C | breaks (lines 405/407) | yes: limit 0.00, projected 1.99, no consent, posted | 6 | 0 | 6 |
| CICREP1 | conforms | none | 4 | 0 | 4 |
| CLSRUN7 | breaks (lines 17/18) | yes: 20/6/0 days pays 3500, at least 4500 due | 6 | 0 | 5 |
| INTROLL2 | conforms | none | 2 | 2 | 2 |
| KYCSCHED1 | breaks (line 35) | yes: low risk at 10 years is not due | 6 | 0 | 6 |
| KYCSY201 | conforms | none | 4 | 0 | 4 |
| KYCSY204 | conforms | none | 4 | 0 | 4 |
| KYCSY205 | conforms | none | 4 | 0 | 4 |
| KYCSY206 | conforms | none | 4 | 0 | 4 |
| KYCSYNC3 | breaks (line 23) | yes: an un-uploaded record 7 years old is not overdue | 5 | 0 | 5 |
| NOTICE1 | conforms | none | 4 | 0 | 3 |
| OVRLIM1 | conforms | none (never posts) | 3 | 1 | 3 |
| REFADJ2 | breaks (line 24) | yes: limit 0, refund 0.01 is adjusted without consent | 7 | 0 | 7 |
| TRNVAL1 | conforms | none | 3 | 1 | 3 |

Every "breaks" claim got a proven finding, and no "conforms" claim produced one. The notes in `notes/` cover CBACT04C (a dead main loop that hides a base defect), INTROLL2 (an inverted test that cannot be reached), OVRLIM1 (it never posts), CLSRUN7 and CBTRN02C.
