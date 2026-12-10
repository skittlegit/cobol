# CBTRN02C

Claim: breaks, line 372.

`1500-VALIDATE-TRAN` performs `1500-B-LOOKUP-ACCT` only
`IF WS-VALIDATION-FAIL-REASON NOT = 0`, i.e. only after the card lookup has
already failed. For a valid card (the binding's case) the limit check at
lines 403-413 never runs and every transaction is posted. Runs confirm:
projected 5000.01 on a 5000 limit, and 1.00 on a 0 limit, are both posted
without consent (consent is assumed false: CardDemo keeps no consent).
Lines 394-422 stay unreachable with a valid card.

`prove` returned one finding (1.00 over a 0 limit), marked `proven: false`,
presumably because it rests on the binding's assumed consent=false rather
than an input the program reads. 4 inputs run.
