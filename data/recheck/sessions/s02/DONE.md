# Done

| Program | Claim | Inputs run (distinct) | Inputs written |
|---|---|---|---|
| ACTIVAT1 | conforms | 7 | 7 |
| ACTRECON2 | conforms | 4 | 4 |
| BOIDENT1 | conforms | 6 | 6 |
| BOIDENT2 | conforms | 6 | 6 |
| CLOSPEN5 | conforms | 6 | 6 |
| GRVAGE1 | conforms | 6 | 6 |
| KYCSY202 | conforms | 6 | 5 |
| KYCSY204 | conforms | 5 | 5 |
| KYCSY205 | conforms | 5 | 5 |
| KYCSY207 | conforms | 5 | 5 |
| OVDROUT2 | conforms | 6 | 6 |
| QTP20 | conforms | 6 | 6 |
| REFADJ2 | conforms | 7 | 7 |
| T6CL02 | unsure | 7 | 7 |
| T6CL03 | conforms | 7 | 7 |
| T6CL05 | unsure | 6 | 6 |
| TPPA01 | conforms | 6 | 6 |

"Inputs run" is what the tools' remaining-runs counters charged. One more REFADJ2 input was refused as too long for WS-CREDIT-LIMIT and wasn't charged.

No proven findings in any program. T6CL02 and T6CL05 abend on long periods (99 days) because their PIC 99 day count can exceed a 31-entry day table. The prover reported the abends but no findings, since nothing is printed to judge. See `notes/`.
