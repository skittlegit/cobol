# General notes

- The tools refuse inputs that overflow a program field: 10000+ days in a 9(4) field, 100 years in 9(2), and percentages with 3 decimals in V99. Truncation at the field limits therefore cannot produce a finding. These refused inputs are left out of the inputs files.
- BOIDENT3 lines 25-26 and 33 cannot run, because the binding fixes the entity type to P.
- CICROLL2 line 27 cannot run, because the update flag is always Y.
- KYCSY204: `> 8` misses day 8, which is overdue under both ways of counting.
- KYCSY207: `> 6` flags day 7. This matches the start-day-counted reading, and flagging early is allowed.
- TPPA03 uses the pre-2023-10-17 threshold of 15%.
- OVDROUT2's registry has no ADH code.
- TRNVAL1 and CBTRN02C both have inverted over-limit gates.
