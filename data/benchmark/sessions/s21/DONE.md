# DONE

| Program   | Rule                  | Claim    | Inputs run | Inputs written | Proven finding |
|-----------|-----------------------|----------|-----------:|---------------:|----------------|
| ACTIVAT1  | card-activation       | breaks   | 5  | 5  | yes: activated flag inverted (line 23) |
| ACTRECON2 | card-activation       | conforms | 5  | 5  | none |
| BOIDENT2  | bo-partnership        | conforms | 5 (+1 refused) | 5 | none |
| BOIDENT3  | bo-partnership        | conforms | 5  | 5  | none |
| CBTRN02C  | over-limit-consent    | breaks   | 5  | 5  | yes: validation test inverted, over-limit posted (line 211) |
| INTCOMP1  | no-capitalisation     | conforms | 4 (+2 refused) | 4 | none |
| INTROLL2  | no-capitalisation     | conforms | 7 (+1 refused) | 7 | none |
| KYCSCHED1 | kyc-periodic-updation | breaks   | 6  | 6  | yes: high risk at 3 years, not 2 (line 27) |
| KYCSY202  | ckycr-update          | breaks   | 6  | 6  | yes: overdue only after 8 days (line 22) |
| KYCSY207  | ckycr-update          | breaks   | 5  | 5  | yes: overdue only after 8 days (line 22) |
| KYCSY208  | ckycr-update          | breaks   | 5  | 5  | yes: NEW override inverted, never overdue (line 27) |
| KYCSYNC2  | ckycr-update          | breaks   | 5  | 5  | yes: comparison reversed, `< 7` (line 27) |
| LATEFEE2  | late-charge           | conforms | 5 (+1 refused) | 5 | none |
| OVDROUT2  | ovd-list              | conforms | 10 | 10 | none |
| OVRLIM1   | over-limit-consent    | conforms | 5 (+1 refused) | 5 | none |
| SANCBAT2  | sanctions-screening   | conforms | 4  | 4  | none |
| T6CL05    | closure-penalty       | breaks   | 6  | 6  | yes: day table never loaded, penalty always 0; abends at 99 days |

"Inputs run" counts the distinct inputs I sent to the tools. Refused inputs did not fit the program's fields and the tool did not count them.
Each claim was written before the program was run, and every claim matched what the tools later showed.
Per-program details are in `notes/<PROGRAM>.md`.
