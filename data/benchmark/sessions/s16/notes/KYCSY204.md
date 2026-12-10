# KYCSY204

Claim: breaks. Line 18 is CONTINUE instead of PERFORM 2000-CHECK-SLA, so
2000-CHECK-SLA (lines 21-29) is dead code and WS-SLA-STATUS prints as spaces
(unmapped) for every input.

Proven: received 2027-01-01, checked 2027-01-09, not uploaded -> overdue
"unmapped:", required True under both countings. (The sweep's "statements never
run" is empty, presumably because dead paragraphs are not counted as statements.)
4 inputs run.
