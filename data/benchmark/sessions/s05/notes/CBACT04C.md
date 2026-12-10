# CBACT04C

- Proven: outstanding 1000.00 and payments 400.00 at 1.25% give interest 12.48; the ceiling on the adjusted base (600) is 7.50.
- Cause: interest is worked out separately for each category balance. The payments category (02/0001) has a 0% rate in the disclosure group, so a payment never lowers the interest. Refunds and reversals are charged at 15%, so their negative balances do reduce it.
- The program ignores the rule's `rate_pct` and always uses 15% / 1201 from the reference data. With `rate_pct` = 0 it still charges 124.89 on 10000.00, which breaks the 0 ceiling.
- The divisor 1201 (instead of 1200) and the truncated COMPUTE both make the interest a little lower. The rule only sets a ceiling, so neither one is a breach.
- Lines 196 and 220 (1050-UPDATE-ACCOUNT) are unreachable with this binding. 196 needs a second account. 220 cannot run because the loop stops as soon as END-OF-FILE = 'Y', so the last account is never rewritten. This is a CardDemo bug, but the interest output does not depend on it.
