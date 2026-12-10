# INTROLL2

- 1500-LOAD-INTEREST-RULE always sets the flag to Y, so interest is always computed.
- Base = outstanding - unpaid fees - credits = balance under the binding, so interest is invariant to unpaid charges. APR 35.99%.
- WS-INTEREST-AMT 9(7)V99 can overflow for very large balances, but that depends on the balance alone.
- No findings over 6 runs (three invariance pairs).
