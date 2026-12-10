# DONE

| Program | Claim | Inputs ran (distinct; refused in brackets) | Inputs written | Result |
|---|---|---|---|---|
| ACTRECON2 | breaks | 4 | 4 | Proven: never seeks consent (31 days, not activated) |
| BOIDENT2 | conforms | 5 | 5 | No findings (inverted control test only over-flags) |
| BOIDENT3 | conforms | 5 | 5 | No findings (C/OTHER branches unreachable via binding) |
| CBACT04C | breaks | 6 | 6 | No findings: line 191 EOF inversion makes interest only -reversals x 1.25% (under-charges); claim did not hold |
| CBTRN02C | breaks | 5 | 5 | Over-limit post found but not proven (consent is a binding assumption); limit check never runs (line 372) |
| CICREP1 | conforms | 5 | 5 | No findings |
| INTROLL2 | conforms | 5 (+1 refused) | 5 | No findings |
| KYCSCHED1 | conforms | 6 | 6 | No findings (medium at 7 years, earlier than required) |
| KYCSY202 | conforms | 5 | 5 | No findings |
| KYCSY207 | conforms | 4 | 4 | No findings |
| KYCSY208 | breaks | 5 | 5 | Proven: inverted > 7 test, overdue false past 7 days |
| OVDROUT2 | conforms | 10 | 10 | No findings |
| OVRLIM1 | breaks | 4 (+3 refused) | 4 | No findings: paise inputs refused (fields hold 0 decimals); claim did not hold |
| QTP22 | breaks | 5 | 5 | Proven: 15% threshold, 10.01% capital not flagged BO |
| REFADJ2 | conforms | 5 (+1 refused) | 5 | No findings (cutoff never computed, so it always asks consent) |
| SANCBAT2 | conforms | 4 | 4 | No findings |
| T6R3C | conforms | 8 (+1 refused) | 8 | No findings |

Notes for each program are in `notes/<PROGRAM>.md`.
