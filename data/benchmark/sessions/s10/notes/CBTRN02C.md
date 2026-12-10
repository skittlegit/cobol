# CBTRN02C

1500-B-LOOKUP-ACCT (lines 407-413): the over-limit ELSE has `CONTINUE` and sets only the description; upstream CardDemo sets `MOVE 102 TO WS-VALIDATION-FAIL-REASON`. With reason 0 the transaction is posted (2000-POST-TRANSACTION). Proven: projected 1.00 > limit 0, no consent -> posted. The reject path (214-215, 230, 447-465) is therefore unreachable through this binding (card/account/expiry are fixed).
