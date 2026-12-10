# INTCOMP1

- The binding sets outstanding = balance + unpaid charges and fees = unpaid charges, so the base (line 22) is exactly the balance: interest cannot depend on unpaid charges.
- Line 24 is inverted (`IF NOT (WS-BASE > ZERO)`): interest is computed only for a non-positive base and is 0 for every valid input. That is a defect, but not one this rule (invariance to unpaid charges) catches.
- Field limits: the harness rejects unpaid charges above 999999.99 and outstanding above 99999999.99 (length check). 6 valid runs, no findings.
