# INTROLL2

- 1500-LOAD-INTEREST-RULE always sets the flag 'Y'; base = (balance + fees) - fees - 0 = balance, interest = base * 36 / 1200 rounded.
- Invariance pairs (same balance, different unpaid_charges), including large balances that overflow WS-INTEREST-AMT: no findings. A sum that overflows WS-OUTSTANDING is refused by the tool, so that truncation path cannot be used.
- Ran 7 (1 refused), wrote 7.
