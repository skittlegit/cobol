# Done

"Ran" counts the distinct inputs the tools accepted. Refused or invalid inputs are noted but not counted. "Written" counts the inputs in `inputs/<PROGRAM>.json`.

| Program | Claim | Ran | Written | Outcome |
|---|---|---|---|---|
| ACTIVAT1 | conforms | 5 | 5 | no findings |
| BOIDENT2 | breaks (31, 32) | 6 | 6 | proven: capital 10.01 / profit 0 -> not BO (AND instead of OR) |
| BOIDENT3 | conforms | 5 | 5 | no findings |
| CBTRN02C | breaks (407) | 5 | 5 | proven: balance 1.00 > limit 0.00, no consent -> posted (inverted limit check) |
| CLOSPEN5 | conforms | 5 | 5 | no findings |
| INTCOMP1 | conforms | 6 (+2 refused) | 6 | no findings; WS-INT overflow noted |
| KYCSCHED1 | conforms | 6 | 6 | no findings |
| KYCSY201 | conforms | 5 | 5 | no findings |
| KYCSY204 | conforms | 5 | 5 | no findings |
| KYCSY207 | breaks (27, 28) | 5 | 5 | proven: 8 days, not uploaded -> not overdue (NOT = ZERO) |
| KYCSY208 | conforms | 5 | 5 | no findings |
| LATEFEE2 | conforms (22 noted) | 5 (+1 refused) | 5 | no findings; formula `.025 / outstanding` is wrong but the rule does not cap the size of the charge |
| NOTICE1 | conforms | 6 | 6 | no findings |
| OVDCHK1 | breaks (OVDLIST.cpy 5; 20) | 4 | 4 | proven: NREGA job card rejected |
| OVRLIM1 | conforms (21, 10, 11 noted) | 3 (+1 refused) | 3 | no findings; the batch loop never runs, so nothing is ever posted |
| REFADJ2 | breaks (WSCUTOFF.cpy 3; 20) | 6 | 6 | proven: limit 1000, refund 20 -> no consent (2% cut-off, not 1%) |
| T6CL04 | breaks (17, 18, 21) | 5 (+1 invalid) | 5 | proven: 16 days / 6 weekend -> 1500, rule requires >= 2500 (per working day, not per calendar day) |

Every claim matched what the tools found: 6 breaks, all proven, and 11 conforms with no findings. Per-program details are in `notes/`.
