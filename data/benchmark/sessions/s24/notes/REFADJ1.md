# REFADJ1

Line 24 does CONTINUE when the refund exceeds the cut-off, leaving the action blank. CONSENT is never printed.

Proven finding: limit 1.99, refund 0.02 gives an unmapped (blank) output, but the rule requires True. Every refund above the cut-off behaves the same way, e.g. limit 1000000 with refund 5000.01.

The cut-off is truncated to 2 decimals, which only lowers it: that errs toward consent and does not cause a breach.
