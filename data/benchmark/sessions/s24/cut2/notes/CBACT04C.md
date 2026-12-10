# CBACT04C

- Line 465 computes `(TRAN-CAT-BAL / DIS-INT-RATE) / 1200`. It divides by the rate, where it should multiply (the original CardDemo has `*`). At 15% this gives balance/18000 instead of balance x 1.25%, so the program charges far less than it should. That is allowed under a ceiling rule.
- The rule breach: interest is worked out per category, and the payments category has a 0% rate, so it is skipped (line 214). Payments never reduce the interest base. Proven: outstanding 10000 with payments 10000 gives a rule ceiling of 0.00, but the program charges 0.55.
- 1050-UPDATE-ACCOUNT (lines 196, 220, 352-370) is never reached. The single-account fixture ends without a second account, and the EOF branch at 220 is not hit because the loop condition is checked first.
