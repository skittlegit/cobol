# KYCSY201

- Lines 27-28: `IF WS-DAYS-SINCE-UPD NOT = ZERO` moves 'NEW' over every non-zero age, which wipes out OVERDUE. It was probably meant to be `= ZERO`.
- Proven finding: received 2027-01-01, checked 2027-01-09 (8 days), not uploaded -> overdue false, where both readings require true.
