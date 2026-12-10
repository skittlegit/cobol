# ACTRECON2

- Lines 19/26: the comparison is inverted. SEEKOTP is printed only for days < 30; from 30 on the card goes to WAIT.
- Proven finding: day 31, not activated, consent not yet sought -> seek_consent=false; both readings require true.
- Seeking consent before day 30 is more than the rule asks and is allowed.
