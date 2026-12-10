# CBACT04C

Claim was "breaks" (payments category at 0% so payments would not reduce the base). Testing showed the claim is wrong for this build: lines 214-216 read `IF DIS-INT-RATE NOT = 0 / CONTINUE / PERFORM 1400-COMPUTE-FEES` -- the `PERFORM 1300-COMPUTE-INTEREST` of upstream CardDemo has been replaced by CONTINUE, so 1300-COMPUTE-INTEREST / 1300-B-WRITE-TX never run, no interest transaction is written, and interest sums to 0. Zero interest is under every ceiling, so no finding is possible under interest-base.

Run: outstanding 1000, payments 400 -> interest 0. The disclosure-group lookup falls to the DEFAULT group (lines 418-419, 437-438).

Lines 196 (second account) and 220 (ELSE of `IF END-OF-FILE = 'N'` inside `PERFORM UNTIL END-OF-FILE = 'Y'`) are unreachable with the one-account binding; 220 is dead code. The file-error branches need I/O failures that rule inputs can't cause.

(The latent defect -- payments not netted because their category's rate is 0% -- would surface if the PERFORM were restored.)
