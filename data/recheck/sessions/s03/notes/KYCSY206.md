# KYCSY206

- A 7-day gap gives INSLA (not overdue) and 8 days gives OVERDUE; the not-counted reading allows both. Day 0 gives NEW (false), which is also allowed.
- WS-DAYS-SINCE-UPD is 9(4). A 10001-day gap is refused as too many digits, so a value wrapping to 0 can't be fed in. 9999 days runs and is reported overdue.
