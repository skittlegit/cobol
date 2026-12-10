# REFADJ1

Conforms to the rule, but line 19 computes `WS-CREDIT-LIMIT * .00` (should be `* .01`),
so the cutoff is always 0: every non-zero refund asks for consent. The rule only demands
consent above min(1% of limit, 5000), so over-asking is allowed. Line 21 (cap at 5000) is
unreachable for every input.
