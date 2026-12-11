# BOIDENT3

- The binding fixes entity type `P`, so the `C` branch (lines 25-26) and the `OTHER` branch with its 15% threshold (line 33) cannot be reached from any rule input. They are dead code under this binding, not a breach. The 15% in `OTHER` would only matter if a partnership were coded with some other entity type.
- The `P` branch uses `> 10.00` on max(capital, profit). No findings.
