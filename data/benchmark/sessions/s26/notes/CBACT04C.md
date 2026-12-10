# CBACT04C

- Line 214 `IF NOT (DIS-INT-RATE NOT = 0)` inverts CardDemo's `IF DIS-INT-RATE NOT = 0`: interest is computed only for categories whose rate is 0, so every interest transaction is 0.00.
- That is a functional defect (no interest charged) but the rule is a ceiling on interest, so 0 never breaks it. Conforms.
- The worst case for the unmutated logic (payments not deducted from the base: outstanding 10000, payments 9999, rate 1.25) printed interest 0.00.
- Lines 196/220 (1050-UPDATE-ACCOUNT) cannot run: the binding loads one account, and line 220 is dead because the loop body runs only while END-OF-FILE = 'N'. Error paths need file failures that no rule input can cause.
