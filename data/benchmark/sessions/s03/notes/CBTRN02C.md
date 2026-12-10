# CBTRN02C
- The `COMPUTE WS-TEMP-BAL = ACCT-CURR-CYC-CREDIT - ACCT-CURR-CYC-DEBIT + DALYTRAN-AMT` is gone (blank lines 404-406); WS-TEMP-BAL stays 0, so `ACCT-CREDIT-LIMIT >= WS-TEMP-BAL` always holds and the 102 OVERLIMIT reject (410-411) can never run.
- Proven: projected 1.01 vs limit 1.00, no consent -> posted.
- Reject path (214-215, 447-465) remains unreachable with this binding since the limit can't be negative and the expiry date is fixed.
