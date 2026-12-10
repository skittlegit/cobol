# BOIDENT3

- The binding fixes entity type 'P', so only the partnership branch (line 29) runs. It flags ownership > 10.00 using the larger of the capital and profit shares, which matches the rule in force.
- Lines 25-26 (company) and 33 (OTHER, which uses an inverted `< 15.00` test that looks wrong on its own terms) cannot be reached through this binding. No rule input chooses the entity type, so these lines stay unrun.
- Inputs with 3 decimals (10.001) are refused because the field holds 2 decimals.
- No findings.
