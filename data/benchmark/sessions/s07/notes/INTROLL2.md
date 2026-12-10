# INTROLL2

- 1500-LOAD-INTEREST-RULE (line 32) is CONTINUE, so INTEREST-RULE-ON is never true; lines 22-26 never run (confirmed: executed lines are 16-21, 29-32). Interest is always 0.00.
- Even if the flag were on, the base would be (balance + charges) - charges = balance, so interest would still be invariant to unpaid charges.
- Lines 22-26 cannot be reached by any rule input; the sweep's empty "never run" list is inconsistent with that.
- 4 runs, no findings.
