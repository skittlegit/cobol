# INTCOMP1

`IF WS-BASE < ZERO` (line 24) is inverted: interest is charged only on a negative base. Through the binding (outstanding = balance + unpaid, credits 0) the base is the balance, never negative, so line 25 is unreachable and interest is always 0 -- invariant to unpaid_charges, so no finding under no-capitalisation. The program would charge (negative) interest only with credits > base, which the binding fixes at 0. It's a real defect, but not one this rule can see.

Field-fit: the tool counts the literal's characters (incl. the point) against the PIC length, so 9999999.99 does not fit WS-UNPAID-FEES.
