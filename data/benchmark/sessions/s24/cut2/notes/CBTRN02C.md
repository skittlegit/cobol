# CBTRN02C

- Line 210 is `CONTINUE` where CardDemo has `PERFORM 1500-VALIDATE-TRAN`. WS-VALIDATION-FAIL-REASON stays 0, so every daily transaction is posted. The over-limit test at line 407 is dead code, and the reject path (214-215, 447-465) never runs.
- Over-limit transactions are posted: projected 1.00 against limit 0.00 gives posted=true. prove reports this as an outcome finding with `proven: false`. That is most likely because consent=false is a binding assumption (CardDemo keeps no consent record), not something the run observes. The defect itself is unconditional.
