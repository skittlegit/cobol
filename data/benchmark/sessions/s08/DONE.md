# Done

"Ran" counts the distinct inputs the tools used against the 30-run budget (inputs the tools refused as not fitting the program's fields are left out). "Written" counts the entries in `inputs/<PROGRAM>.json`.

| Program   | Claim    | Ran | Written | Proven finding |
|-----------|----------|-----|---------|----------------|
| ACTIVAT1  | conforms | 6   | 6       | none |
| BOIDENT3  | conforms | 5   | 5       | none |
| CBTRN02C  | conforms | 3   | 3       | none (but nothing ever posts: XREF key never set, line 382) |
| CICREP1   | conforms | 4   | 4       | none |
| CICROLL2  | breaks   | 4   | 4       | day 31, no dispute → within_sla (line 20 `<= 31`) |
| CLOSPEN5  | breaks   | 4   | 4       | penalty 0 when >= 500 due (inverted 88 switch, lines 10/11/20) |
| GRVAGE2   | conforms | 4   | 4       | none |
| INTCOMP1  | conforms | 4   | 4       | none (line 25 `* 1200` should be `/ 1200`: outside this rule) |
| INTROLL2  | conforms | 6   | 6       | none |
| KYCSCHED1 | conforms | 5   | 5       | none (high risk due at 1 yr: earlier, allowed) |
| KYCSY201  | breaks   | 4   | 4       | 8 days, not uploaded → status blank (line 18 CONTINUE, not PERFORM) |
| OVDCHK1   | conforms | 10  | 10      | none |
| OVRLIM1   | breaks   | 4   | 5       | over limit, no consent → posted (line 42 `<` should be `>`) |
| QTP21     | breaks   | 5   | 5       | 10.01% capital → not BO (15% bands, lines 7/9) |
| REFADJ1   | conforms | 4   | 4       | none (cutoff `* .00` over-asks for consent: allowed) |
| SANCBAT2  | conforms | 4   | 4       | none |
| TRNVAL1   | breaks   | 4   | 4       | over limit, no consent → posted (validation is a no-op, line 25) |

Every "breaks" claim was confirmed by a proven finding, and no "conforms" program produced one. Notes for the non-obvious cases are in `notes/`.
