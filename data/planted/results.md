# A14: drift planted by the user, found blind

- **no finding on an unchanged or conformant copy:** pass
- **recall:** FAIL

```json
{
 "false alarms": {
  "programs": 68,
  "with findings": []
 },
 "recall": {
  "violating": 0,
  "found": 0,
  "recall": null,
  "interval": null
 },
 "pass": {
  "no finding on an unchanged or conformant copy": true,
  "recall": false
 },
 "reported": {
  "sweep alone": {
   "violating": 0,
   "found": 0,
   "recall": null,
   "interval": null
  },
  "with the bypass": {
   "violating": 0,
   "found": 0,
   "recall": null,
   "interval": null
  },
  "bypass alarms": [],
  "labels": {
   "unchanged": 68
  },
  "claims": {
   "unchanged: conforms": 64,
   "unchanged: breaks": 2,
   "unchanged: unsure": 2
  },
  "cost (USD)": 7.41
 }
}
```

| Program | Changed | Label | Claim | Sweep | Sweep + Claude | With bypass |
| --- | --- | --- | --- | --- | --- | --- |
| ACTIVAT1 | - | unchanged | conforms | False | False | False |
| ACTRECON2 | - | unchanged | conforms | False | False | False |
| BATCHCT2 | - | unchanged | conforms | False | False | False |
| BOIDENT1 | - | unchanged | conforms | False | False | False |
| BOIDENT2 | - | unchanged | conforms | False | False | False |
| BOIDENT3 | - | unchanged | conforms | False | False | False |
| CBTRN02C | - | unchanged | conforms | False | False | False |
| CICREP1 | - | unchanged | conforms | False | False | False |
| CICROLL2 | - | unchanged | conforms | False | False | False |
| CKYQUEUE2 | - | unchanged | conforms | False | False | False |
| CLOSPEN1 | - | unchanged | conforms | False | False | False |
| CLOSPEN2 | - | unchanged | conforms | False | False | False |
| CLOSPEN3 | - | unchanged | conforms | False | False | False |
| CLOSPEN5 | - | unchanged | conforms | False | False | False |
| CLOSPEN6 | - | unchanged | conforms | False | False | False |
| CLOSPN5D | - | unchanged | conforms | False | False | False |
| CLSRUN7 | - | unchanged | conforms | False | False | False |
| GRVAGE1 | - | unchanged | conforms | False | False | False |
| GRVAGE2 | - | unchanged | conforms | False | False | False |
| INTCOMP1 | - | unchanged | conforms | False | False | False |
| INTROLL2 | - | unchanged | conforms | False | False | False |
| KYCSCHED1 | - | unchanged | conforms | False | False | False |
| KYCSY201 | - | unchanged | conforms | False | False | False |
| KYCSY202 | - | unchanged | conforms | False | False | False |
| KYCSY203 | - | unchanged | conforms | False | False | False |
| KYCSY204 | - | unchanged | conforms | False | False | False |
| KYCSY205 | - | unchanged | conforms | False | False | False |
| KYCSY206 | - | unchanged | conforms | False | False | False |
| KYCSY207 | - | unchanged | conforms | False | False | False |
| KYCSY208 | - | unchanged | conforms | False | False | False |
| KYCSYNC2 | - | unchanged | conforms | False | False | False |
| KYCSYNC3 | - | unchanged | conforms | False | False | False |
| LATEFEE1 | - | unchanged | conforms | False | False | False |
| LATEFEE2 | - | unchanged | conforms | False | False | False |
| NOTICE1 | - | unchanged | conforms | False | False | False |
| OVDCHK1 | - | unchanged | conforms | False | False | False |
| OVDROUT2 | - | unchanged | conforms | False | False | False |
| OVRLIM1 | - | unchanged | breaks | False | False | False |
| QTP18 | - | unchanged | conforms | False | False | False |
| QTP19 | - | unchanged | conforms | False | False | False |
| QTP20 | - | unchanged | conforms | False | False | False |
| QTP21 | - | unchanged | conforms | False | False | False |
| QTP22 | - | unchanged | conforms | False | False | False |
| REFADJ1 | - | unchanged | conforms | False | False | False |
| REFADJ2 | - | unchanged | conforms | False | False | False |
| SANCBAT2 | - | unchanged | conforms | False | False | False |
| SCRNGATE1 | - | unchanged | conforms | False | False | False |
| T6BO01 | - | unchanged | conforms | False | False | False |
| T6BO02 | - | unchanged | conforms | False | False | False |
| T6BO03 | - | unchanged | conforms | False | False | False |
| T6BO04 | - | unchanged | conforms | False | False | False |
| T6BO05 | - | unchanged | breaks | False | False | False |
| T6CL01 | - | unchanged | conforms | False | False | False |
| T6CL02 | - | unchanged | unsure | False | False | False |
| T6CL03 | - | unchanged | conforms | False | False | False |
| T6CL04 | - | unchanged | conforms | False | False | False |
| T6CL05 | - | unchanged | unsure | False | False | False |
| T6P4C | - | unchanged | conforms | False | False | False |
| T6P4D | - | unchanged | conforms | False | False | False |
| T6R3C | - | unchanged | conforms | False | False | False |
| T6R4A | - | unchanged | conforms | False | False | False |
| T6R4E | - | unchanged | conforms | False | False | False |
| TPPA01 | - | unchanged | conforms | False | False | False |
| TPPA02 | - | unchanged | conforms | False | False | False |
| TPPA03 | - | unchanged | conforms | False | False | False |
| TPPA04 | - | unchanged | conforms | False | False | False |
| TRNVAL1 | - | unchanged | conforms | False | False | False |
| UNSOLIC1 | - | unchanged | conforms | False | False | False |
