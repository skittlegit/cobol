# INTCOMP1
- The base is outstanding - unpaid - credits, where outstanding = balance + unpaid (from the binding). That leaves the balance, so interest cannot depend on the unpaid charges.
- The harness counts the decimal point toward field length, so WS-OUTSTANDING takes at most 8 integer digits. An overflow in the balance + unpaid sum is refused, not truncated.
- Pairs at the field extremes give no findings.
- Runs: 6 (4 more were refused for length).
