# INTROLL2

- 1500-LOAD-INTEREST-RULE always sets the flag. The base is (balance + unpaid) - unpaid - 0 = balance, so interest does not depend on unpaid charges.
- No findings, including the invariance pairs (balance 10000 with 0 / 590 unpaid). The tool refused 9999999.99 unpaid as too long for WS-UNPAID-FEES.
- Ran 5 accepted inputs (1 refused), wrote 5.
