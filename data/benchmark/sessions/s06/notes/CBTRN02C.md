# CBTRN02C

- Line 372 inverts the test: `IF NOT (WS-VALIDATION-FAIL-REASON = 0)` performs
  1500-B-LOOKUP-ACCT only when the card xref lookup failed. For the bound card
  (xref found) the account is never read, so the over-limit check at 407 never
  runs and every transaction posts.
- Runs: projected 5000.01 / limit 5000, projected 1.00 / limit 0 and
  250000.00 / 250000 all posted. The 1.00 / 0 run is reported as a finding with
  `proven: false`, probably because consent is a binding assumption
  (CardDemo keeps no consent record) rather than an input the program reads.
- Side effect seen in the runs: lines 556-557 run (REWRITE INVALID KEY, reason
  109) because the account record was never read. The reason is set after
  validation, so the posting still happens.
