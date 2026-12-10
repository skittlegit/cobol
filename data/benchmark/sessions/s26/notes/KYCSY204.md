# KYCSY204

- `> 7` days -> OVERDUE matches the "start day not counted" reading; day 7 is not overdue, which the other reading allows.
- Day 0 -> NEW (not overdue), which is allowed.
- 10000+ days does not fit PIC 9(4); the tool refuses such input, so the wrap to NEW cannot be exercised.
- Tried 8-day gaps across a month end, a leap February and a year end: no findings.
