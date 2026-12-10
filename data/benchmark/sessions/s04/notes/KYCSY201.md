# KYCSY201

- Line 22 `IF NOT (WS-DAYS-SINCE-UPD > 7)` marks 1-7 days OVERDUE and 8+ days INSLA: the condition is inverted.
- Proven finding: received 2027-01-01, checked 2027-01-09 (8 days), not uploaded -> overdue false; both readings require true.
- Day 0 prints NEW (not overdue), which the rule allows.
