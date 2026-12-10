# KYCSY204
- `> 7` gives OVERDUE, which matches the start-day-not-counted reading. NEW at 0 days is harmless.
- The WS-DAYS-SINCE-UPD 9(4) overflow (>= 10000 days) is refused by the harness, so truncation cannot be shown.
- Runs: 2 distinct inputs (both landed on 8 days); 1 refused.
