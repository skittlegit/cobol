# INTCOMP1 (same applies to INTROLL2)

The base is (balance + unpaid) - unpaid = balance, so interest doesn't depend
on unpaid charges. I suspected overflow, but the harness limits
WS-OUTSTANDING to 11 characters (about 99,999,999.99), so interest at 3% a
month fits easily in WS-INT 9(7)V99. Invariance pairs at the top of the
range showed no finding.
