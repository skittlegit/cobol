# Done

"Ran" counts distinct inputs the tools charged (30 minus runs left). Inputs the harness refused as not fitting a field were not charged.

| Program   | Claim    | Ran | Written | Proven finding |
|-----------|----------|-----|---------|----------------|
| ACTIVAT1  | breaks   | 6   | 10      | yes: unactivated card at 31 days is never asked for consent (line 23) |
| BOIDENT2  | conforms | 4   | 7       | none |
| CBACT04C  | breaks   | 4   | 7       | yes: interest = bal x rate * 1200 (line 465) |
| CBTRN02C  | breaks   | 3   | 6       | yes: WS-TEMP-BAL never computed, so over-limit transactions are posted (404-407) |
| CICROLL2  | breaks   | 5   | 7       | yes: SLA test inverted (lines 20-23) |
| CLOSPEN5  | breaks   | 5   | 7       | yes: delay never computed, so the penalty is always 0 (line 26) |
| INTROLL2  | conforms | 4   | 8       | none |
| KYCSCHED1 | breaks   | 6   | 7       | yes: high risk never set due (line 28) |
| KYCSY202  | conforms | 5   | 5       | none |
| KYCSY203  | breaks   | 4   | 6       | yes: NEW override negated (line 27) |
| KYCSY207  | conforms | 5   | 5       | none |
| KYCSY208  | conforms | 5   | 5       | none |
| KYCSYNC3  | breaks   | 5   | 6       | yes: due = receipt + 8 (line 18) |
| OVRLIM1   | breaks   | 5   | 6       | none: the claim was wrong. Fields with paise are refused; whole-rupee logic is correct |
| QTP20     | breaks   | 5   | 6       | yes: QTP20K still uses the old 15% threshold |
| REFADJ1   | breaks   | 4   | 6       | yes: a cutoff above 4999 is raised to 5000 (line 20) |
| SCRNGATE1 | conforms | 4   | 4       | none |
