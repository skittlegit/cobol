# KYCSY207

- Line 27 `IF WS-DAYS-SINCE-UPD NOT = ZERO MOVE 'NEW'` (siblings use `= ZERO`): any non-zero day count ends as NEW, so OVERDUE never survives.
- Proven: received 2027-03-01, checked 2027-03-09 (8 days), not uploaded -> overdue false; both readings require true.
