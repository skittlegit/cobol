# INTCOMP1 (no-capitalisation)

- Line 18 is `CONTINUE` and 2000-CALC (lines 21-28) is never performed, so WS-INT is
  always 0.00. The interest is trivially the same whatever the unpaid charges are, so
  the invariance holds. No findings.
- If the PERFORM were restored, 2000-CALC removes the unpaid fees from the base, which
  also conforms.
- The tool rejects values longer than the field, counting the decimal point (e.g.
  '9999999.99' for PIC 9(7)V99), so the overflow probes couldn't be run.
