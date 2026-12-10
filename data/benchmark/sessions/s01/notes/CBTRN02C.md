# CBTRN02C

- Line 372 `IF WS-VALIDATION-FAIL-REASON = 1` (CardDemo: `= 0`). The reason is reset to 0 at line 208 and 1500-A-LOOKUP-XREF only ever sets 100, so 1500-B-LOOKUP-ACCT (line 373, with the over-limit test at 407) never runs. Every transaction with a valid card is posted.
- prove reported the over-limit post (projected 1.00 > limit 0, consent false → posted) as a finding with `proven: false`. That is likely because consent is an assumption in the binding (CardDemo records no consent), not something the program reads.
- Lines 394-420 can't be reached through any input while line 372 stays as it is.
- Ran 5, wrote 5.
