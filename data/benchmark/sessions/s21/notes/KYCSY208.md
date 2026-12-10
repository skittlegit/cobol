# KYCSY208

- Line 22 uses the correct `> 7`, but line 27 is `IF NOT (WS-DAYS-SINCE-UPD = ZERO)` -> NEW, which overwrites OVERDUE for every non-zero day count. Nothing is ever reported OVERDUE.
- Proven: 8 days, not uploaded -> overdue false. 30 days and 365 days give the same result.
- Ran 5, wrote 5.
