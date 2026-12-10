# INTROLL2

Base = (balance + unpaid) - unpaid - 0 = balance, so interest does not depend on unpaid_charges.
The overflow I suspected (balance + unpaid > 9(9)V99) is rejected by the harness as unreadable, so
no invariance break is reachable. Interest overflows WS-INTEREST-AMT 9(7)V99 at very large balances,
but identically for every unpaid_charges value. Looks conforming.
