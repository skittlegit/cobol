# ACTIVAT1

- Line 23 tests `NOT (WS-ACTIVATED = 'Y')` -> NONE, i.e. the activated flag is inverted. Unactivated cards never get SEEKOTP or CLOSE.
- Proven: days_since_issue=31, not activated, consent not sought -> seek_consent false; both readings require true.
- Secondary: `> 30` / `> 7` only match the "start day not counted" reading; the counted reading wants action at 30 / 7, but that reading alone does not make a finding.
- Ran 5 inputs, wrote 5.
