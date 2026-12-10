# Field-limit probes (all refused by the tools as not fitting the program)

- INTCOMP1: unpaid charges of Rs 1 crore or more would truncate in WS-UNPAID-FEES
  PIC 9(7)V99 and break invariance. The binding refuses such values, and also
  refuses any balance + charges longer than WS-OUTSTANDING.
- KYCSY208: gaps of 10000+ days would wrap WS-DAYS-SINCE-UPD PIC 9(4) to "NEW" or
  "INSLA". The binding refuses them.
- T6R3C: waits of 100+ months would wrap PIC 99 to 0. The binding refuses them.
  Waits of 31+ days always cover a whole calendar month, so the 30-day reading
  is always met.
- QTP18: shares with 3 decimals (10.001) are refused.

Closure-penalty programs (BATCHCT2, CLOSPEN2, CLOSPEN6) share the same CALDLYP
copybook. It matches the rule's least_calendar_delay, and each program takes the
max with its own working-day figure. Large elapsed values (up to 9999) and holidays
that exhaust the working days produced no findings.

CBTRN02C: the statements the sweep never runs are I/O error paths, an invalid card,
expiry, a new TCATBAL record and a negative amount. Every one is fixed by the
binding (a single shipped transaction of 1.00), so no rule input reaches them.
