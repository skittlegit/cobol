# KYCSY208
- Line 22 has `< 7` where it should be `> 7`. Days 1-6 are flagged OVERDUE (stricter than the rule, so allowed), but days >= 7 print INSLA, so overdue=false.
- Proven at 30 days with no upload. 8 days also prints false, where both readings require true.
- Runs: 4.
