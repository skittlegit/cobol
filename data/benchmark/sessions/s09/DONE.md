# Done

"Ran" = distinct inputs the tools executed (refused inputs not counted); "Wrote" = entries in `inputs/<PROGRAM>.json`.

| Program | Claim | Proven finding | Ran | Wrote |
|---|---|---|---|---|
| ACTIVAT1 | breaks | yes: 31 days, unactivated, not sought gives seek_consent=false | 4 | 4 |
| BOIDENT3 | conforms | none | 3 | 4 |
| CBTRN02C | conforms | none (never posts: account key unset, line 394) | 2 | 4 |
| CICROLL2 | breaks | yes: 31 days, no dispute gives within_sla | 4 | 4 |
| INTCOMP1 | conforms | none | 6 | 6 |
| INTROLL2 | conforms | none (interest always 0: 88-level mismatch) | 2 | 4 |
| KYCSCHED1 | breaks | yes: high risk, 2 years gives due=false | 4 | 5 |
| KYCSY204 | conforms | none | 2 | 4 |
| KYCSY205 | conforms | none | 3 | 3 |
| KYCSY208 | breaks | yes: 30 days, not uploaded gives overdue=false | 4 | 4 |
| KYCSYNC2 | conforms | none | 3 | 3 |
| LATEFEE2 | conforms | none | 4 | 4 |
| OVRLIM1 | breaks | yes: balance 1 > limit 0, no consent gives posted=true | 3 | 4 |
| REFADJ2 | conforms | none | 5 | 5 |
| T6CL02 | breaks | yes: 10 days / 2 weekend / nothing outstanding gives penalty 0 (and abends past 31 days) | 4 | 5 |
| TRNVAL1 | conforms | none | 3 | 3 |
| UNSOLIC1 | conforms | none | 3 | 3 |

Per-program details are in `notes/`.
