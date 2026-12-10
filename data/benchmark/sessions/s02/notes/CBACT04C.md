# CBACT04C

My claim (breaks) was right, but the lines I gave were wrong.

- I expected payments (02/0001) to carry a 0% rate and so never reduce the base.
- What the runs show: every disclosure-group READ returns status 23 (lines 418, 419 and 437 execute).
  - Lines 436-438 only move 'DEFAULT' to the key. They never perform 1200-A-GET-DEFAULT-INT-RATE, so DIS-INT-RATE stays at a stale or uninitialised value.
  - All four categories therefore get the same rate, which behaves as a large negative multiplier (about -10000 / 1200 per unit of balance).
- Effect: when the adjusted base is positive, interest is negative (allowed: it is below the ceiling). When credits (payments, refunds or reversals) exceed the outstanding amount, the program charges positive interest where the rule's ceiling is 0.00.
- Proven findings:
  - outstanding 100, refunds 250, reversals 99.99: interest 2083.25 (ceiling 0)
  - outstanding 0, payments 0.01: interest 0.08 (ceiling 0)
- Line 196/220 (1050-UPDATE-ACCOUNT) never runs: the loop exits on EOF without the final update. That doesn't affect the bound output.
