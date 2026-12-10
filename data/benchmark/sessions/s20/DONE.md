# DONE

Runs are inputs the tools actually ran (inputs the program could not read are counted separately).

| Program  | Claim    | Inputs run (+unreadable) | Inputs written | Proven finding |
|----------|----------|--------------------------|----------------|----------------|
| ACTIVAT1 | conforms | 6                        | 6              | none |
| BOIDENT3 | conforms | 3 (+1)                   | 3              | none |
| CBTRN02C | conforms | 2                        | 2              | none (posting loop never runs, line 202) |
| CICREP1  | breaks   | 5                        | 5              | yes: dispute test inverted (line 22) |
| CICROLL2 | conforms | 4                        | 4              | none |
| INTROLL2 | unsure   | 3 (+1)                   | 5              | none (overflow input refused by harness) |
| KYCSY202 | conforms | 3 (+1)                   | 3              | none |
| KYCSY205 | conforms | 3                        | 3              | none |
| KYCSY208 | conforms | 3                        | 3              | none |
| KYCSYNC3 | conforms | 4 (+1)                   | 4              | none (due = receipt - 7 over-flags; line 26 now run) |
| NOTICE1  | breaks   | 5                        | 5              | yes: notice test inverted (line 16) |
| OVDROUT2 | breaks   | 4                        | 4              | yes: NREGA job card missing from OVD registry |
| OVRLIM1  | conforms | 2 (+2)                   | 2              | none (consent load never performed; stricter) |
| REFADJ1  | conforms | 5 (+1)                   | 5              | none |
| REFADJ2  | conforms | 5                        | 5              | none (cap 4999 is stricter) |
| T6BO02   | breaks   | 6                        | 6              | yes: legacy 15% threshold, capital share ignored |
| TRNVAL1  | conforms | 3 (+1)                   | 4              | none |

Notes are in `notes/` for CBTRN02C, INTROLL2, KYCSYNC3 and OVRLIM1.
