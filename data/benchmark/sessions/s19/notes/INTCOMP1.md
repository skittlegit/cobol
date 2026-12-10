Base = (balance + unpaid) - unpaid - 0 = balance, so interest is invariant to unpaid charges. Tried to make
WS-OUTSTANDING (9(9)V99) overflow with balance + charges, but the tool refuses inputs whose sum does not fit
(two refused, not counted in the inputs file). Line 27 (negative base) is unreachable: the base is never negative
under this binding.
