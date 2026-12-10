# KYCSY205

- Line 22 tests `< 7` instead of `> 7`: 1-6 days -> OVERDUE (harmless, over-flagging is allowed), 7+ days -> INSLA.
- Any gap of 8+ days with nothing uploaded breaks both countings. Proven: received 2000-01-01, checked 2027-05-18 (9999 days) -> overdue false. 8 days and 30 days give the same outcome.
- Day 7 is INSLA: that breaks only the counted reading, so it is not a finding on its own.
