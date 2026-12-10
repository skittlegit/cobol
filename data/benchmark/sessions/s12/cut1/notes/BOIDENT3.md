# BOIDENT3

The binding fixes the entity type to P and control to N. With that, the program flags BO when max(capital, profit) > 10.00, and the rule says the same. `prove` found nothing. The program would not read inputs with three decimals (10.001), so the truncation boundary cannot be tested. Lines 25-26 (C) and 33 (OTHER, which still uses the old 15% threshold) cannot be reached under this binding. Line 33 would be wrong if a partnership were ever coded with an entity type other than P, but no bound input reaches it.
