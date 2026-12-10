# INTCOMP1

- Binding feeds balance + unpaid into WS-OUTSTANDING and unpaid into WS-UNPAID-FEES; line 22 subtracts it back, so the base is the balance and interest is invariant to unpaid charges. No findings.
- Side observation (not a rule breach): WS-INT PIC 9(7)V99 truncates high-order digits — balance 999,999,000.00 gives interest 8303.33 instead of 30,008,303.33. It does not depend on unpaid charges, so the no-capitalisation rule is not broken, but it is a real overflow.
- Inputs whose sum exceeds PIC 9(9)V99 are refused by the harness.
