# BOIDENT3

No findings. The binding fixes the entity type to 'P', so only the partnership branch (lines 29-30) can run. Lines 25-26 (company) and 33 (WHEN OTHER, which uses an inverted `< 15.00` test) cannot be reached through the binding. Line 33 would be wrong for other entity types, but those fall outside this rule's interface.
