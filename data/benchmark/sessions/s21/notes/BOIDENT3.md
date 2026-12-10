# BOIDENT3

- Binding fixes WS-ENTITY-TYPE = 'P', so only lines 28-31 (P branch, > 10.00 on max(capital, profit)) run. Correct for the 10% rule.
- Lines 25-26 (company branch) and 33 (WHEN OTHER with an outdated 15% threshold) cannot be reached through the binding: no rule input sets entity type. Line 33 would be wrong for a partnership, but it is never a partnership's path here.
- run on 5 inputs: all outputs correct. Ran 5, wrote 5.
