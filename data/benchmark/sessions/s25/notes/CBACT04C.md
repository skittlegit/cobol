# CBACT04C (interest-base)

- Line 188 reads `PERFORM UNTIL NOT (END-OF-FILE = 'Y')`; CardDemo's original is `UNTIL
  END-OF-FILE = 'Y'`. END-OF-FILE starts 'N', so the condition is true at once and the
  loop body never runs (the sweep confirms lines 189-220 never execute). No interest
  transaction is written, so interest = 0.
- The rule is a ceiling (interest <= rate x adjusted base), so 0 never breaks it. No
  findings in 4 runs (mixed payments, refunds and reversals; a base driven negative by refunds).
- I'd still flag it as a defect: the batch charges no interest and never updates accounts.
- If the loop were fixed, interest would be computed per category balance. With the
  binding's negative credit balances at the same 15% rate, the credits net out of the
  base, so that should still conform.
