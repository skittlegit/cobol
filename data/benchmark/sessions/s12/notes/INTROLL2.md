# INTROLL2

Rule no-capitalisation. 1500-LOAD-INTEREST-RULE sets the flag to 'Y', so the
calculation always runs. The base is outstanding (balance + charges) - charges
+ credits = balance, because credits are bound to 0. Interest is invariant to
unpaid charges, so there are no findings across 6 inputs, including
invariance pairs at 0.17 and 99,999,000.

Latent defect: line 23 adds WS-CREDITS to the base instead of subtracting it,
which would charge interest on credits. The binding cannot express this (credits
are fixed at 0), and it falls under interest-base rather than this rule.
