# LATEFEE1

- Days-past-due test (> 3) is right.
- Line 28 charges 3% of WS-TOTAL-AMT-DUE; WS-OUTSTANDING-AMT is read but never used.
- Proven outcome: dpd 4, outstanding 0, total due 1000 -> charge 30.00 (rule: <= 0).
- Proven invariance: charge depends on total_due (100 vs 5000 with outstanding 100 -> 3.00 vs 150.00).
- Runs used: 4.
