# CBTRN02C

Claim (made before running): breaks, via WS-TEMP-BAL (S9(09)V99, line 187)
truncating a projected balance >= 1,000,000,000.00 in the COMPUTE at line 403.

What the runs showed:
- The truncation is real: projected 1,000,000,000.50 against limit 1,000.00 ran
  lines 407-408 (CONTINUE, i.e. "within limit") and went to 2000-POST-TRANSACTION.
- But `posted` came out false: 2000-POST-TRANSACTION (lines 424-444) updates
  TCATBAL and the account and never performs 2900-WRITE-TRANSACTION-FILE, so
  TRANSACT-FILE never gets a record. Under this binding `posted` is always false,
  which the rule always allows. No finding is possible; the claim was wrong in effect.
- The overflow is still a latent defect: if the write were restored, the inputs in
  inputs/CBTRN02C.json with projected >= 1e9 would post over the limit without consent.
5 distinct inputs run, no findings.
