# INTCOMP1

The interest base is (balance + unpaid) - unpaid = balance, so interest is invariant to unpaid_charges.
WS-INT (9(7)V99) can overflow for very large balances, but the overflow depends only on the balance, so
invariance still holds. Pairs at 0.01, at rounding edges and at large balances gave no findings. Conforms.
