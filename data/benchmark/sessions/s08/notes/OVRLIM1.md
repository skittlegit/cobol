# OVRLIM1

Proven finding: balance 1 over a limit of 0, no consent → POSTED: Y (5001 over 5000 the
same). Line 42 tests `WS-PROJECTED-BAL < WS-CREDIT-LIMIT`; it should be `>`. As written
the program demands consent for in-limit spends and waves through over-limit ones.
Fields are PIC 9(7) with no decimals, so paise-level balances cannot be read.
