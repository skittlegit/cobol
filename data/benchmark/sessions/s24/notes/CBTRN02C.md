# CBTRN02C

Line 210 is `CONTINUE` where `PERFORM 1500-VALIDATE-TRAN` should be. Validation never runs, so the over-limit check (lines 403-413) is dead code and every daily transaction gets posted.

Run evidence: projected 5000.01 against a 5000.00 limit with consent=false is posted, and the run executes no line in 370-422.

The prover lists the breach as a finding but with `proven: false`, apparently because consent=false comes from the binding's `assume` (CardDemo keeps no consent record), not from the program. The breach is real for any cardholder who did not consent.
