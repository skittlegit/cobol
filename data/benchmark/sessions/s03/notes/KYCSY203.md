# KYCSY203
- Line 27: `IF NOT (WS-DAYS-SINCE-UPD = ZERO)` overwrites every non-zero result with NEW, so nothing is ever OVERDUE.
- Proven: received 2027-01-01, checked 2027-01-09 (8 days), not uploaded -> overdue false.
