# Done

"Ran" = distinct inputs counted by the tools (refused inputs that did not fit a field are not counted; noted in brackets). "Wrote" = entries in `inputs/<PROGRAM>.json`. "Outcome" is what testing showed.

| Program | Claim | Ran | Wrote | Outcome |
|---|---|---|---|---|
| ACTRECON2 | conforms | 4 | 4 | no findings |
| BOIDENT3 | breaks | 5 | 5 | proven: partnership never flagged BO (P branch does CONTINUE) |
| CBACT04C | conforms | 6 | 6 | **claim wrong**: rate lookup removed (line 213) leaves a negative garbage rate; credit balances get positive interest (refunds 0.01 -> 0.08), proven |
| CBTRN02C | breaks | 5 | 5 | over-limit transactions posted (limit check never performed); finding reported but unproven (consent is a binding assumption) |
| CICROLL2 | conforms | 4 | 4 | no findings |
| INTCOMP1 | conforms | 6 (+2 refused) | 6 | no findings (inverted test zeroes interest; still invariant) |
| INTROLL2 | conforms | 4 | 4 | no findings (rule flag never set; interest always 0) |
| KYCSCHED1 | conforms | 6 (+1 refused) | 6 | no findings (low risk at 9 years is earlier than required) |
| KYCSY202 | conforms | 4 (+1 refused) | 4 | no findings |
| KYCSY205 | breaks | 6 | 6 | proven: inverted `< 7` test, 8+ days not overdue |
| KYCSY206 | conforms | 4 | 4 | no findings |
| LATEFEE2 | conforms | 4 (+1 refused) | 4 | no findings |
| NOTICE1 | conforms | 5 | 5 | no findings |
| OVRLIM1 | breaks | 5 (+3 refused) | 5 | **claim likely wrong**: the paise-truncation inputs are refused; all readable inputs conform |
| REFADJ1 | breaks | 5 | 5 | proven: inverted test, refund above cut-off adjusted without consent |
| SCRNGATE1 | conforms | 4 | 4 | no findings |
| T6CL03 | breaks | 9 | 9 | proven: working-day count underpays the per-calendar-day penalty (15/5/0 -> 1500, needs >= 2000) |

Notes per program are in `notes/`.
