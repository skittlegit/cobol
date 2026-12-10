# CBACT04C

Claim: breaks (claimed before running: payments at a 0% rate never reduce the base).

What the runs showed (rate fixed at 1.25%/month by the binding):
- Credit categories do not behave as negative interest. A credit balance on its own
  produces *positive* interest: payments 400.00 -> 3333.33, payments 1.00 -> 8.33,
  refunds 100.00 -> 833.33, reversals 100.00 -> 833.33. The adjusted base is <= 0,
  so the ceiling is 0.00: **proven finding** (prove: outstanding 0, payments 400.00
  -> interest 3333.33 against `<= 0.00`).
- With a purchase balance alongside, totals swing to large negatives
  (1000/400 -> -5000.00; 1000/0/250/99.99 -> -5416.75), which are under the ceiling.
- So the claimed mechanism (payments skipped) is not what happens; the real break
  is how negative category balances flow through 1300-COMPUTE-INTEREST
  (line 465) and the TRAN-AMT written (line 490).
- Lines 196/220/352-370 (1050-UPDATE-ACCOUNT) and the error paths are not reachable
  with a single account and good files.
