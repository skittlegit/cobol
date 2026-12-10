# KYCSYNC3

Line 18 is a CONTINUE where `COMPUTE WS-DUE-DAY = WS-RECEIPT-DAY + 7` belongs, so WS-DUE-DAY stays 0.
The status is OVERDUE for every check date after the epoch (2020-01-01 = day 0), even one day after
receipt or after the upload. That over-flags, which the rule allows, so the bench proves nothing.
Line 26 (OK), which no sweep input ran, runs only when the check date is the epoch day itself
(received 2020-01-01, checked 2020-01-01). Still a real defect: the exception list is useless.
