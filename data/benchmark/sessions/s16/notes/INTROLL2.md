# INTROLL2

Claim: conforms. 1500-LOAD-INTEREST-RULE (line 31) is never performed, so
INTEREST-RULE-ON is false and lines 22-27 never run; interest prints 0.00 for
every input, which is trivially invariant to unpaid charges. The disabled logic
would also conform (base = outstanding - fees - credits). Lines 22/24/25 cannot be
reached by any input. 3 inputs run, no findings; unpaid 9999999.99 refused as too
long for WS-UNPAID-FEES.
