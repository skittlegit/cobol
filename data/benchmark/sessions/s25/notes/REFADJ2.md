# REFADJ2 (refund-cutoff)

- Line 20 is `COMPUTE WS-CUTOFF = WS-CREDIT-LIMIT / WS-CUTOFF-PCT` with PCT = .01, so the
  cut-off is 100 x the limit instead of 1%, capped at 5000.
- Proven: limit 49.99, refund 0.50 gives consent_required = false; the rule's cut-off
  is 0.4999.
- Same breach in other runs: 1000.00/10.01, 99999.99/1000.00 and 250000.00/4999.99
  all return ADJUST, though each refund is beyond 1% of the limit.
- From limit 100000.00 upwards, 100 x limit overflows PIC 9(7)V99 and is truncated
  (no ON SIZE ERROR). The cut-off becomes a small value (0 at exactly 100000.00), so
  the program asks for consent. That's allowed, but it's an accident.
