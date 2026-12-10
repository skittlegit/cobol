# CBTRN02C

The expiry test at line 414 is inverted: it rejects with reason 103 when the
account expires after the transaction date. The bound account always does, so
the transaction is always rejected and never posted, and posted = false always
meets the over-limit rule. The limit test at line 407 (limit >= cycle credit -
cycle debit + amount) is itself correct. Lines 212 and 425+ cannot be reached
under this binding.
