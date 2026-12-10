# Done

"Ran" = distinct inputs the tools counted against the 30-input budget; "Wrote" = entries in `inputs/<PROGRAM>.json`.

| Program | Claim | Proven finding? | Ran | Wrote |
|---|---|---|---|---|
| ACTIVAT1 | conforms | no | 7 | 7 |
| ACTRECON2 | conforms | no | 4 | 4 |
| BATCHCT2 | breaks (line 20) | yes: 15/5/0 days -> 1500, needs >= 2000 (penalty counted per working day, rule says per calendar day) | 7 | 7 |
| BOIDENT3 | conforms | no | 6 | 6 |
| CBACT04C | breaks (214, 465) | no: the claim was wrong. 1300-COMPUTE-INTEREST is never performed, so interest is always 0 | 1 | 4 |
| CBTRN02C | breaks (407, 410, 411) | yes: projected 1.00 > limit 0, no consent -> posted | 4 | 4 |
| INTCOMP1 | conforms | no (inverted test at line 24, but interest is always 0) | 3 | 5 |
| KYCSCHED1 | breaks (31) | yes: medium risk, 9 years -> not due | 7 | 7 |
| KYCSY202 | conforms | no | 4 | 5 |
| KYCSY206 | conforms | no | 5 | 5 |
| KYCSY207 | conforms | no | 5 | 5 |
| KYCSYNC2 | conforms | no | 5 | 5 |
| LATEFEE2 | conforms | no | 6 | 6 |
| OVDROUT2 | conforms | no | 10 | 10 |
| OVRLIM1 | breaks (10, 11, 42) | no: the claim was not borne out. The harness refuses fractional amounts for the PIC 9(7) fields, and whole-rupee inputs behave correctly | 5 | 5 |
| REFADJ2 | conforms | no | 8 | 8 |
| TPPA02 | breaks (TPPA02S lines 6, 13) | yes: capital 10.01 -> not BO (stale 15% limit) | 5 | 5 |
| TPPA04 | breaks (24) | yes: capital 10.01 -> not BO (stale 15% limit) | 5 | 5 |

Notes on BATCHCT2, BOIDENT3, CBACT04C, CBTRN02C, INTCOMP1, OVRLIM1 and TPPA02 are in `notes/`.
