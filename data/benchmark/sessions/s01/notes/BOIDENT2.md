# BOIDENT2

- Ownership test `> 10.00` on capital or profit matches the 2025 rule.
- Line 33 `WS-CONTROL-IND NOT = 'Y'` is inverted: with the binding's control = 'N' every partner is BO. That over-flags, which the rule allows (is_bo is unconstrained at or below 10%). It is a real code defect but not a rule breach.
- No findings over 5 inputs (both marks ±0.01, extremes). Ran 5, wrote 5.
