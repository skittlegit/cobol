# REFADJ1 (refund-cutoff)

- Line 21 caps the cut-off at 5001 instead of 5000. That only applies once the
  truncated 1% of the limit exceeds 5000.00, i.e. limit >= 500001.00. Refunds of
  5000.01-5001.00 are then adjusted without consent.
- Proven: limit 500001.00, refund 5001.00 gives consent_required = false; the rule requires true.
- At limit 500000.01, 1% truncates to 5000.00, so the cap isn't hit and the cut-off is correct.
- Truncating 1% of a limit like 1000.50 (10.005 becomes 10.00) only lowers the
  cut-off, which asks for consent more often. That's allowed.
