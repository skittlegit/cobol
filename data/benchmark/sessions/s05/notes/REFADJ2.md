# REFADJ2

- Line 21 (`IF NOT (WS-CUTOFF > WS-CUTOFF-CAP) MOVE CAP`) makes the cutoff max(1% of the limit, 5000) instead of the lower of the two.
- Every input below breaks the rule (consent not asked when it must be):
  - limit 100000.00, refund 1000.01
  - limit 1000000.00, refund 5000.01
  - limit 0.00, refund 0.01
- The proven finding shown was limit 0 / refund 0.01.
