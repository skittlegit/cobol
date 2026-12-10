# Done

"Ran" is distinct inputs counted by the tools (refused inputs aren't counted). "Wrote" is the number of entries in `inputs/<PROGRAM>.json`.

| Program | Claim | Proven finding? | Ran | Wrote |
|---|---|---|---|---|
| ACTIVAT1 | conforms | no | 6 | 6 |
| BOIDENT2 | breaks (line 32, inverted profit test) | yes | 5 | 5 |
| BOIDENT3 | conforms | no | 5 | 5 |
| CBACT04C | breaks (lines 214, 465) | yes | 10 | 10 |
| CBTRN02C | breaks (lines 187, 403, 407) | no: loop never runs, nothing posted | 5 | 5 |
| CICREP1 | breaks (lines 25-26, no BREACH) | yes | 4 | 4 |
| CKYQUEUE2 | conforms | no | 3 | 4 |
| INTCOMP1 | conforms | no | 8 | 8 |
| KYCSCHED1 | conforms | no | 5 | 5 |
| KYCSY201 | breaks (lines 27-28, NEW override) | yes | 4 | 4 |
| KYCSY203 | breaks (line 18, check never performed) | yes | 3 | 3 |
| KYCSY204 | breaks (lines 22-23, no OVERDUE) | yes | 4 | 4 |
| KYCSY208 | breaks (lines 22-23, no OVERDUE) | yes | 4 | 4 |
| OVRLIM1 | breaks (lines 37-38, inverted consent) | yes | 3 | 5 |
| T6P4C | breaks (line 7, legacy 15% threshold) | yes | 4 | 4 |
| T6R3C | breaks (lines 12-14, negated eligibility) | yes | 5 | 5 |
| TRNVAL1 | conforms | no | 2 | 3 |

Two claims were off; see the notes:

- **CBACT04C**: the claim of breaks was right, but the cause wasn't the 0% payment rate I expected. The disclosure-group lookup fails with status 23 and the default rate is never read (lines 436-438), so a stale rate applies to every category. Interest goes positive when credits exceed the outstanding amount.
- **CBTRN02C**: I claimed breaks over a field-width truncation (WS-TEMP-BAL S9(09)V99), but END-OF-FILE starts at 'Y' (line 146), so no transaction is ever processed or posted and the over-limit rule can't be broken.
