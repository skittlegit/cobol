# INTCOMP1

Claim: conforms (line 18 noted as a defect, not a breach).

Line 18 is `CONTINUE` where `PERFORM 2000-CALC` belongs, so `WS-INT` keeps
its initial 0 and the program always prints `INT: 0000000.00`. Interest that is
always 0 does not depend on unpaid charges, so the no-capitalisation
invariance holds. 2000-CALC (lines 22-28) is unreachable; had it run it
subtracts the unpaid fees from the base, which also conforms. 3 runs (one
pair differing only in unpaid charges), no findings. An unpaid-charges value
of 9999999.99 was refused by the field.
