# ACTRECON2

- No branch ever sets WS-ACTION to SEEKOTP; an unactivated card past 30 days falls through `CONTINUE` (line 21) and keeps REVIEW → seek_consent=false.
- Proven finding: days_since_issue=31, not activated, consent not sought → seek_consent false, both readings require true.
- Day 30 (WAIT) also fails the "start day counted" reading, but not every reading, so it is not a finding on its own.
- Ran 4 inputs, wrote 4.
