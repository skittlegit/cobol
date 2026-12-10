# BOIDENT3

- The binding fixes entity type 'P' and feeds max(capital, profit) into WS-OWN-PCT.
- The P branch (line 29) uses `> 10.00`, matching the current rule.
- Lines 25-26 (company, `>= 10`) and 33 (other, `> 15`) can't be reached through this binding, so no rule input can run them.
- 5 inputs (4 distinct runs) at the 10% mark: no findings.
