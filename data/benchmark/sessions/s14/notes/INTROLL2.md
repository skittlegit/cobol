# INTROLL2

- The base is `(balance + unpaid) - unpaid - 0` = balance, which is never negative. Line 24 tests `< ZERO` (inverted), so line 25 never runs and interest is always 0. That is invariant to unpaid charges, so the program conforms.
- The only way to make the base negative is to overflow `WS-OUTSTANDING` (PIC 9(9)V99) with balance + unpaid > 999,999,999.99. The harness refuses that input ("too many digits"), so line 25 cannot be reached with a valid input. `WS-UNPAID-FEES` also accepts at most 9 characters, e.g. "999999.99".
