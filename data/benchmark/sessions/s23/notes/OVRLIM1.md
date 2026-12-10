# OVRLIM1

Claimed breaks: PIC 9(7) whole-rupee fields would drop paise (5000.50 against 5000.00 is posted). The bench refuses
fractional amounts for these fields ("holds 0 decimals"), so that case can't be run. For whole-rupee inputs
that fit, the comparison and the consent test are correct: no findings at the boundaries (1/0, 250001/250000,
9999999/9999998, at the limit, with consent). In this harness my claim is not borne out; it holds only if
real feeds carry paise into these fields.
