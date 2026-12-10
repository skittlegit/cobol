# INTROLL2

- 1500-LOAD-INTEREST-RULE moves 'Y' to the flag before anything else, and the interest is computed only `IF NOT (INTEREST-RULE-ON)`; lines 22-25 are unreachable by any input. Interest prints 0 always: no capitalisation, invariant to unpaid charges.
- If the flag were 'N', the base would be outstanding - unpaid fees - credits, which also excludes the fees.
- An input with unpaid_charges 9999999.99 was refused (too long for WS-UNPAID-FEES as the bench counts it), so it was not run and does not count.
- 3 inputs proved: no findings.
