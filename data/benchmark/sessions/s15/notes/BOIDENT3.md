# BOIDENT3
- Binding fixes entity type 'P', so only lines 28-31 run. Lines 25-26 (company) and 33 (OTHER, stale 15.01 threshold) are unreachable through the binding; no rule input can enter them.
- Line 33 would be wrong for a partnership if the entity code were mis-keyed, but that is outside the bound interface. No findings.
