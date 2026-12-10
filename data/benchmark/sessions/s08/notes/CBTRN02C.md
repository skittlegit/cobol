# CBTRN02C

Line 382 is `CONTINUE` where CardDemo has `MOVE DALYTRAN-CARD-NUM TO FD-XREF-CARD-NUM`.
The XREF key is never set, so the READ at 383 always takes INVALID KEY (reason 100) and
every transaction is rejected. Confirmed by `run`: even a 1.00 balance against a 250000
limit is not posted; 1500-B-LOOKUP-ACCT (373, 394-421) and 2000-POST-TRANSACTION are
unreachable from any rule input.

Against the over-limit rule this conforms (nothing posted, so the limit is never
breached), but the program is functionally broken: no valid transaction ever posts.
The over-limit test itself (407: limit >= balance → post) would conform.
