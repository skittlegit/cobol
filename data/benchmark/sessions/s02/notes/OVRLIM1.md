# OVRLIM1

- Lines 37-38: `IF WS-CONSENT-REC-FOUND NOT = 'Y'` sets consent-on-file. The logic is inverted: no consent record means over-limit transactions are allowed, and consent given means they are blocked.
- Proven finding: projected 5001, limit 5000, no consent -> posted true, where the rule requires false.
- The 9(7) integer fields mean the tool refuses paise values, so the paise-truncation idea couldn't be tested.
