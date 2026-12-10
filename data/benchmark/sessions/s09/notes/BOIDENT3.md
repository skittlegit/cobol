# BOIDENT3
- Binding fixes entity type P and control N, and feeds max(capital, profit). Line 29 `> 10.00` matches the rule's more-than-10%.
- Lines 25-26 (company) and 33 (OTHER, which inverts to `NOT > 15`) cannot be reached through the binding: entity type is always P.
- 10.005 is refused (field holds 2 decimals), so there is no gap between the marks that the program can be given.
- No findings in 3 runs.
