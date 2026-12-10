# OVRLIM1
- Line 43 `NOT (consent NOT = 'Y')` reduces to consent = 'Y'. So an over-limit transaction is rejected only WITH consent, and posted without it. This is the opposite of the rule.
- Proven: balance 1, limit 0, no consent gives posted=true.
- Both fields are PIC 9(7) integers, so fractional amounts are refused.
- Runs: 3 (1 refused).
