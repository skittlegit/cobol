# REFADJ2
- Cutoff = limit x .01 (truncated to the cent), capped at 5000; CONSENT when refund > cutoff. Truncation lowers the cutoff, which errs toward consent.
- Tried sub-cent cutoffs (1000.50 gives 10.005; 1999.99 gives 19.9999), the cap edge 500000.01, and the maximum limit. No findings.
- WS-CONSENT-WINDOW (6) in the copybook is never used. The rule's 7-day consent window is omitted from the rulebook.
- Runs: 5.
