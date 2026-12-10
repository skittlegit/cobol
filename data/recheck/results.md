# A13: conformant programs, second blind round

**Gate:** no proven finding on 68 programs with no known defect (34 unmodified, 34 patched in A11). **Pass:** True.

## Reported, not gated

- **claims:** {"base breaks": 1, "base conforms": 33, "patched breaks": 1, "patched conforms": 31, "patched unsure": 2}
- **sweep alone finds:** []
- **inputs given:** 367
- **valid inputs:** 367
- **cost (USD):** 12.27

## Programs

| Case | Session | Claim | Inputs | Sweep | Sweep + Claude |
| --- | --- | --- | --- | --- | --- |
| base:ACTIVAT1:- | s02 | conforms | 7 | False | False |
| base:ACTRECON2:- | s02 | conforms | 4 | False | False |
| base:BOIDENT2:- | s02 | conforms | 6 | False | False |
| base:BOIDENT3:- | s03 | conforms | 5 | False | False |
| base:CICREP1:- | s04 | conforms | 5 | False | False |
| base:CICROLL2:- | s03 | conforms | 5 | False | False |
| base:CKYQUEUE2:- | s04 | conforms | 5 | False | False |
| base:CLOSPEN5:- | s02 | conforms | 6 | False | False |
| base:GRVAGE2:- | s04 | conforms | 4 | False | False |
| base:INTCOMP1:- | s01 | conforms | 6 | False | False |
| base:INTROLL2:- | s03 | conforms | 8 | False | False |
| base:KYCSCHED1:- | s04 | conforms | 5 | False | False |
| base:KYCSY201:- | s04 | conforms | 4 | False | False |
| base:KYCSY202:- | s02 | conforms | 6 | False | False |
| base:KYCSY203:- | s04 | conforms | 4 | False | False |
| base:KYCSY204:- | s02 | conforms | 5 | False | False |
| base:KYCSY205:- | s02 | conforms | 5 | False | False |
| base:KYCSY206:- | s03 | conforms | 5 | False | False |
| base:KYCSY207:- | s02 | conforms | 5 | False | False |
| base:KYCSY208:- | s01 | conforms | 3 | False | False |
| base:KYCSYNC2:- | s01 | conforms | 5 | False | False |
| base:KYCSYNC3:- | s03 | conforms | 5 | False | False |
| base:LATEFEE2:- | s04 | conforms | 4 | False | False |
| base:NOTICE1:- | s04 | conforms | 4 | False | False |
| base:OVDCHK1:- | s03 | conforms | 4 | False | False |
| base:OVDROUT2:- | s02 | conforms | 6 | False | False |
| base:OVRLIM1:- | s04 | breaks | 5 | False | False |
| base:REFADJ1:- | s04 | conforms | 5 | False | False |
| base:REFADJ2:- | s02 | conforms | 7 | False | False |
| base:SANCBAT2:- | s03 | conforms | 4 | False | False |
| base:SCRNGATE1:- | s01 | conforms | 4 | False | False |
| base:T6R3C:- | s01 | conforms | 5 | False | False |
| base:TRNVAL1:- | s03 | conforms | 5 | False | False |
| base:UNSOLIC1:- | s03 | conforms | 4 | False | False |
| patched:BATCHCT2:- | s01 | conforms | 8 | False | False |
| patched:BOIDENT1:- | s02 | conforms | 6 | False | False |
| patched:CBTRN02C:- | s01 | conforms | 6 | False | False |
| patched:CLOSPEN1:- | s03 | conforms | 8 | False | False |
| patched:CLOSPEN2:- | s01 | conforms | 8 | False | False |
| patched:CLOSPEN3:- | s04 | conforms | 5 | False | False |
| patched:CLOSPEN6:- | s01 | conforms | 8 | False | False |
| patched:CLOSPN5D:- | s04 | conforms | 6 | False | False |
| patched:CLSRUN7:- | s03 | conforms | 8 | False | False |
| patched:GRVAGE1:- | s02 | conforms | 6 | False | False |
| patched:LATEFEE1:- | s04 | conforms | 6 | False | False |
| patched:QTP18:- | s01 | conforms | 3 | False | False |
| patched:QTP19:- | s04 | conforms | 5 | False | False |
| patched:QTP20:- | s02 | conforms | 6 | False | False |
| patched:QTP21:- | s03 | conforms | 5 | False | False |
| patched:QTP22:- | s01 | conforms | 5 | False | False |
| patched:T6BO01:- | s03 | conforms | 5 | False | False |
| patched:T6BO02:- | s01 | conforms | 5 | False | False |
| patched:T6BO03:- | s03 | conforms | 5 | False | False |
| patched:T6BO04:- | s01 | conforms | 5 | False | False |
| patched:T6BO05:- | s01 | breaks | 5 | False | False |
| patched:T6CL01:- | s04 | conforms | 5 | False | False |
| patched:T6CL02:- | s02 | unsure | 7 | False | False |
| patched:T6CL03:- | s02 | conforms | 7 | False | False |
| patched:T6CL04:- | s03 | conforms | 8 | False | False |
| patched:T6CL05:- | s02 | unsure | 6 | False | False |
| patched:T6P4C:- | s01 | conforms | 5 | False | False |
| patched:T6P4D:- | s01 | conforms | 5 | False | False |
| patched:T6R4A:- | s04 | conforms | 4 | False | False |
| patched:T6R4E:- | s03 | conforms | 5 | False | False |
| patched:TPPA01:- | s02 | conforms | 6 | False | False |
| patched:TPPA02:- | s04 | conforms | 4 | False | False |
| patched:TPPA03:- | s03 | conforms | 5 | False | False |
| patched:TPPA04:- | s01 | conforms | 6 | False | False |
