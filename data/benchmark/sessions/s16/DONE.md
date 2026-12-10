# Done

"Run" = distinct inputs sent to run/prove (from the tool's runs-left counter;
refused inputs that the program could not read are noted). "Written" = entries in
inputs/<PROGRAM>.json.

| Program   | Claim    | Run | Written | Result of testing |
|-----------|----------|-----|---------|-------------------|
| ACTRECON2 | conforms | 5   | 5       | no findings |
| BOIDENT2  | conforms | 2 (+2 refused) | 4 | no findings |
| BOIDENT3  | conforms | 4 (+1 refused) | 4 | no findings |
| CBACT04C  | breaks   | 8   | 13      | **proven**: credit balances alone yield positive interest (payments 400 -> 3333.33, ceiling 0) |
| CBTRN02C  | breaks   | 4   | 6       | no findings: WS-TEMP-BAL overflow does bypass the limit check, but the program never writes TRANSACT-FILE, so `posted` is always false |
| CLOSPN5D  | breaks   | 4   | 5       | **proven**: penalty module disabled, 0.00 where >= 500 is due |
| INTROLL2  | conforms | 3 (+1 refused) | 4 | no findings (interest always 0) |
| KYCSY201  | conforms | 2 (+2 refused) | 5 | no findings |
| KYCSY204  | breaks   | 4   | 5       | **proven**: SLA check never performed, overdue unmapped |
| KYCSYNC2  | conforms | 4 (3 executed) | 4 | no findings |
| LATEFEE2  | conforms | 4 (3 executed) | 4 | no findings (charge always 0) |
| OVDCHK1   | breaks   | 4   | 6       | **proven**: NPR letter rejected |
| OVDROUT2  | breaks   | 3   | 5       | **proven**: NPR letter routed MANUAL |
| OVRLIM1   | breaks   | 3 (+1 refused) | 4 | **proven**: over-limit transaction posted without consent |
| REFADJ1   | breaks   | 5   | 6       | **proven**: cutoff = limit / .01; refund above 1% adjusted without consent |
| REFADJ2   | conforms | 4 (+1 refused) | 5 | no findings |
| UNSOLIC1  | conforms | 3 (+1 refused) | 4 | no findings |

Claims that testing did not bear out: CBTRN02C (claimed breaks; no finding is
possible because nothing is ever posted). In CBACT04C the break is real but the
mechanism differs from the claim (see notes/CBACT04C.md).
