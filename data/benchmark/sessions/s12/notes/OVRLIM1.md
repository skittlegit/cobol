# OVRLIM1

Rule over-limit-consent. The claim was "breaks", because the amounts are integer
PIC 9(7) and a few paise over the limit would compare equal. The tool refuses
fractional amounts for these fields ("holds 0 decimals"), so the case cannot be
run. For whole-rupee amounts the logic is correct: consent-on-file is reset to N
on every transaction and set only when the consent record is found; over the
limit without consent leaves the transaction unposted. No findings on 4 distinct
inputs run (1 more refused). The paise truncation remains a design risk if the field were
ever fed decimal amounts.
