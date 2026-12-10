# INTROLL2

- 1500-LOAD-INTEREST-RULE sets the flag to 'Y' before the check, so the interest branch always runs.
- The interest base is outstanding (= balance + unpaid) minus unpaid, which is just the balance. Interest is the same whatever the unpaid charges are: tested at 400,000,000.00 with 0 and 5000.00 unpaid, and at 99,990,000.00 with 0 and 9999.99.
- WS-INTEREST-AMT 9(7)V99 overflows silently above about 333,333,333 of balance (999,999,999.00 gives 9999999.97). It is still invariant to unpaid charges, and lower interest is not something this rule checks.
- When balance + unpaid would overflow WS-OUTSTANDING, the tool refuses the input.
