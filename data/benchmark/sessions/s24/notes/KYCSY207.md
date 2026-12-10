# KYCSY207

Line 22 is inverted: `IF NOT (days > 7)` gives OVERDUE for 1-7 days and INSLA for more than 7.

Proven finding: 8 days, not uploaded. Overdue is false, and both readings require True.
