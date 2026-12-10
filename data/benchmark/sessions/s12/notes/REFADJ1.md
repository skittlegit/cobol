# REFADJ1

Rule refund-cutoff. Line 23 `IF NOT (refund > cutoff)` puts CONSENT at or below
the cut-off and ADJUST above it, which is inverted. Proven: limit 0 and refund
0.01 gives consent_required=false, but true is required. The same holds at limit
1,000,000 with refund 5000.01 and at limit 100,000 with refund 1000.01. The
cut-off computation itself (1% truncated, capped at 5000) is fine.
