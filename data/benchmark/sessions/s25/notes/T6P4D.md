# T6P4D (bo-partnership)

- The nested program T6BOSV (line 28) still applies the 15% threshold from before the
  2023-10-17 amendment. The current rule is more than 10%.
- Proven: capital 10.01%, profit 0% gives is_bo = false; the rule requires true. Any
  share in (10, 15] is missed (10.01 to 15.00 at two decimals).
- 15.01 is identified correctly.
