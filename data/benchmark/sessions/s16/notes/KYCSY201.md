# KYCSY201

Claim: conforms. OVERDUE when days since receipt > 7 (line 22); day 0 is
relabelled NEW (line 27) which is never an overdue case. Matches the
start-day-not-counted reading of the 7-day CKYCR deadline.
Gaps of 10,000+ days (which would wrap PIC 9(4)) are refused by the tool.
2 valid runs, no findings. Written inputs add the leap-day and year-end crossings
and a 9,999-day gap (2000-07-01 -> 2027-11-16).
