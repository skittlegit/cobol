# CBACT04C

Rule interest-base (ceiling on the payment-, refund- and reversal-adjusted
base). The claim was "breaks": payments sit in a 0% disclosure category, so
in the per-category computation at 465 they would not reduce interest.

In practice, 1300-COMPUTE-INTEREST adds to WS-TOTAL-INT but never PERFORMs
1300-B-WRITE-TX (the CardDemo original does), so no interest transaction is
written to TRANSACT-FILE. The bound output (sum of TRAN-AMT) is always 0. That
satisfies the ceiling, so no finding is possible and the claim turned out wrong.
1050-UPDATE-ACCOUNT also never runs: line 220 is unreachable after EOF, and
196 needs a second account, which the binding never creates.

The missing write is still a functional defect: interest is computed and then
thrown away. The rule cannot see it, because charging less is allowed.
