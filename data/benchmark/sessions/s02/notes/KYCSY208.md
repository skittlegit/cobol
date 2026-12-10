# KYCSY208

- Same defect as KYCSY204. Lines 22-23: when days > 7 the program does CONTINUE instead of moving 'OVERDUE', so the status stays blank.
- Proven finding: 8 days, not uploaded -> overdue unmapped, where both readings require true.
