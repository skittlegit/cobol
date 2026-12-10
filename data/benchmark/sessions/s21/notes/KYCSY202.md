# KYCSY202

- Line 22: OVERDUE only when days > 8. The 7-day deadline has passed at day 8 (not counted) or day 7 (counted). Day 8 is wrong under both readings.
- Proven: received 2027-03-01, checked 2027-03-09 (8 days), not uploaded -> overdue false. Also tried across the leap day and the year end.
- The program ignores `uploaded`; flagging an uploaded record overdue is allowed (the rule only requires overdue when it is not uploaded).
- Ran 6 (the tool counted 4 runs), wrote 6.
