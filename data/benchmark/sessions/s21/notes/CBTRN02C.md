# CBTRN02C

- Line 211 reads `IF WS-VALIDATION-FAIL-REASON NOT = 0` -> 2000-POST-TRANSACTION. That is inverted versus CardDemo (`= 0`): rejected (102 OVERLIMIT) transactions are posted, valid ones go to DALYREJS.
- Proven: projected_balance 1.00 over credit_limit 0.00, no consent -> posted = true; the rule requires false.
- Lines 417-418, 476-523, 551 depend on fixed record data (expiry date, TCATBAL key, a 1.00 positive amount), not on rule inputs, so they cannot be reached through this binding.
- Ran 5, wrote 5.
