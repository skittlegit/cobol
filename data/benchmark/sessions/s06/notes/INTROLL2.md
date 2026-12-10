# INTROLL2

- Base = (balance + unpaid) - unpaid = balance, so interest is invariant to
  unpaid charges. No findings.
- I tried to make WS-OUTSTANDING (9(9)V99) overflow so that the unpaid
  charges would change the base. The tool refuses those inputs (the value is
  too long for the field), so the overflow cannot be tested.
- WS-INTEREST-AMT is 9(7)V99, so interest of 10,000,000 or more (a balance of
  about 333,333,334 or more at 3%/month) would be truncated. That truncation
  is the same for every unpaid amount, so it does not break invariance.
