# KYCSY205

- Same defect as KYCSY201: line 22 `IF NOT (WS-DAYS-SINCE-UPD > 7)` gives OVERDUE to 1-7 days and INSLA to 8+ days.
- Proven finding: 8 days, not uploaded -> overdue false; both readings require true.
