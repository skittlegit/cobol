# CBTRN02C

Rule over-limit-consent. The over-limit check at 407 (`limit >= temp bal`, else
reason 102) is correct.

Line 414 `IF NOT (ACCT-EXPIRAION-DATE >= tran date) CONTINUE ELSE reject 103`
is inverted: an account that has not expired is rejected with reason 103. The
bound account 7 expires after the transaction date, so every run is rejected
(run confirmed: lines 417-418 executed, posted=false, even with projected 1.00
and limit 250000). Never posting is always allowed by the rule, so there is no
rule finding. Still, it is a serious functional defect: no valid transaction is
ever posted, and 2000-POST-TRANSACTION (212, 425-444) is unreachable through
the binding.
