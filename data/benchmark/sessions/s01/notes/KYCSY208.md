# KYCSY208

- Line 22 `IF NOT (WS-DAYS-SINCE-UPD > 7)` inverts the SLA test. Days 1-7 come out OVERDUE (allowed), days 8+ come out INSLA (overdue=false), and day 0 is NEW.
- Proven finding: received 2000-01-01, checked 2027-05-01, not uploaded → overdue false where both readings require true. The other day-8 inputs gave the same result; prove listed one finding.
- Ran 5, wrote 5.
