# CICROLL2

Claim: breaks (lines 7-8, 16, 27).

`WS-CIC-UPDATE-FLAG` has VALUE 'Y' while its 88 `CIC-UPDATE-ON` is VALUE 'N',
and nothing sets the flag, so line 16 is always false and every run prints
`DEFER` (mapped to "deferred"), which no reading allows: an open dispute
requires "hold", a settled one "within_sla" or "sla_breached".
`prove` gave a proven finding (0 days, no dispute -> deferred). 4 runs.
Even with the flag on, the `<= 30` test would match the start-day-not-counted
reading.
