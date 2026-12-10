# CBTRN02C

- Line 407 `IF ACCT-CREDIT-LIMIT <= WS-TEMP-BAL CONTINUE ELSE reject 102`: posts exactly when the projected balance reaches or exceeds the limit, rejects when inside it. Inverted comparison.
- Proven: balance 1.00 / limit 0.00 / no consent -> posted. Same for 5000.01/5000.00, 250001/250000.
- Unrun lines (file errors, invalid card/account, expiry, negative amount, TCATBAL create) are fixed by the binding's records and not reachable through the rule inputs.
