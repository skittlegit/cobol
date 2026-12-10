# CBACT04C

Claim: conforms (line 188 suspect as a defect, but not a rule breach).

Line 188 reads `PERFORM UNTIL NOT (END-OF-FILE = 'Y')`. END-OF-FILE starts
'N', so the condition is already true and the body (lines 189-220) never runs:
no category balance is read and no interest transaction is written. Interest
is always 0, inside the interest-base ceiling for any input. The runs confirm
this: only open/close paragraphs execute, interest "0".

Latent issue were the loop fixed: payments sit in category 02/0001 at a 0%
disclosure rate, so `IF DIS-INT-RATE NOT = 0` skips them and payments would
not reduce the interest base (interest on outstanding - refunds - reversals),
which would break the rule whenever payments > 0. No input can reach that code
now, so the sweep's unreached lines (189-220, 326-515) stay unreachable.
2 runs, no findings.
