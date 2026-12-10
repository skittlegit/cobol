# ACTIVAT1

- Line 27 `WS-CONSENT-DAYS > 8` closes only from 9 working days; the rule requires closure after 7 (not counted: >7, counted: >=7).
- Proven finding: 8 working days since consent sought, consent refused, not renewed -> program prints SEEKOTP (close=false); both readings require close=true.
- 7 working days is also a breach under the "counted" reading only, so not a proven finding.
