# GRVAGE2

Line 19 is inverted: `IF NOT (WS-DAYS-OPEN > 30)`. Complaints 30 days old or younger are escalated (allowed: the rule permits earlier eligibility), but anything older than 30 days stays N.

Proven finding: complaint 2026-03-01, checked 2026-06-30. Eligible is false, and both readings require True.
