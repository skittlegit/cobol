# CBTRN02C
- 1500-VALIDATE-TRAN (370-378) has lost its PERFORM 1500-A-LOOKUP-XREF. XREF-ACCT-ID is never loaded, so the account READ at 395 always takes INVALID KEY (reason 101) and every transaction is rejected. The run trace confirms this: 397-398 run, and 403-420 and 2000-POST-TRANSACTION never run.
- Because nothing is posted, posted=false always, which the over-limit rule allows. There is a functional defect (no transaction ever posts) but no breach of the over-limit rule. The limit test at 407 (`limit >= projected`) would be correct if it were reached.
- Lines 403-444 and 469-579 cannot be reached through any rule input: the account key does not depend on the bound fields.
