# CBTRN02C

- Line 212 has `CONTINUE` where CardDemo calls `PERFORM 2000-POST-TRANSACTION`: valid transactions are never written to TRANSACT-FILE (posted=false even well within the limit, e.g. balance 100 on a 5000 limit).
- That is a functional defect, but the rule only forbids posting over the limit without consent, so never posting cannot break it. The over-limit test at line 407 is also correct (`limit >= balance`).
- Lines 375/385/397/417 cannot be reached: the binding fixes the card, the account and the transaction date.
