# KYCSY203 (ckycr-update)

- Line 22 is `IF NOT (WS-DAYS-SINCE-UPD > 7)`, which inverts the deadline. Days 1-7
  show OVERDUE and days 8+ show INSLA.
- Proven: received 2027-01-01, checked 2027-01-09 (8 days), not uploaded gives
  overdue = false. Both countings require true. Every not-uploaded case of 8+ days
  breaks the rule; the inputs cover month ends and the 2028 leap day.
- KYCSY202 is the same program without the NOT, and it conforms.
