# BOIDENT2

- Line 32 tests `WS-PROFIT-PCT < WS-BO-THRESHOLD`; the rule needs `>`.
- Proven finding: capital 0.00, profit 10.01 gives is_bo = N where the rule requires Y.
- Side effect: profit below 10% flags BO, which the rule allows (over-inclusion is not a breach).
