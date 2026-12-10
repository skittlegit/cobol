# CBTRN02C

- Line 405 subtracts `DALYTRAN-AMT` where the CardDemo original adds it. With the binding (cycle credit = projected - 1.00, debit 0, amount 1.00), the program compares the limit with projected - 2.00. Any projected balance up to the limit + 2.00 is posted without consent.
- Proven: limit 0.00, projected 1.99, no consent, posted. `prove` reports one representative finding. From the code, 5000.01, 5001.00 and 5002.00 against a 5000.00 limit should also post, and 5002.01 should be rejected. I did not inspect those runs one by one.
