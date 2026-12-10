# CBACT04C

Claim (from reading): breaks, because the 0% payments category would never reduce the interest base.

Under the bench the disclosure-group read for account 1 returns status 23 (lines 418-419). Line 436 tests
`DISCGRP-STATUS NOT = '23'`, which is inverted, so the DEFAULT group is never read (lines 437-438, 444-460
never run). The rate actually used is whatever DIS-GROUP-RECORD holds, which behaves as -10000 (1000.00
outstanding gives -8333.33). Every category is charged at that rate, payments included, so:

- a debit base gives negative "interest" (a credit), which is under the ceiling and allowed;
- a credit base (refunds, reversals or payments larger than the outstanding amount) gives *positive*
  interest on a zero adjusted base. Proven: outstanding 0, reversals 0.01 gives interest 0.08, ceiling 0.00.

The bug the bench proves is the inverted default-rate test at line 436 together with the negative rate,
not the payments path I claimed (here payments are netted, at the garbage rate).
