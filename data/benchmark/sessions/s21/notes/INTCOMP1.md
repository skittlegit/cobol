# INTCOMP1

- 2000-CALC computes a base (outstanding - fees - credits) but never computes WS-INT from it; WS-INT stays 0 (or is set to 0). Interest is therefore constant and invariant to unpaid_charges, as the rule requires. The program is functionally incomplete (it charges no interest at all), but that is not something this rule forbids.
- Pairs with and without unpaid charges: no findings. Two overflow-sized inputs were refused by the field-size check.
- Ran 4 (2 refused), wrote 4.
