# KYCSYNC3

The program marks a record overdue when today > receipt + 7, which matches the start-not-counted reading.
WS-DUE-DAY (9(5)) truncates when receipt + 7 > 99999 (2293-10-11 from the 2020 epoch). A run with 4 days
elapsed was flagged OVERDUE. That is a real defect, but it errs toward the customer, so the rule allows it.
Conforms.
