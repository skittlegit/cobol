# REFADJ2

- Line 21 `IF WS-CUTOFF < WS-CUTOFF-CAP` raises the cutoff to 5000 whenever 1% of the limit is below it, which makes it max(1%, 5000) instead of min.
- Proven finding: limit 0, refund 0.01 -> no consent; the rule requires consent (the cutoff is 0). Every limit under 5 lakh with a refund between 1% of the limit and 5000 behaves the same way (e.g. limit 100000, refund 1000.01).
- Above 5 lakh it is wrong too: 1% of the limit is above 5000, is never capped, and becomes the cutoff. Limit 1000000 gives cutoff 10000, so a refund of 5000.01 is adjusted without consent. The prover reports one finding per program.
