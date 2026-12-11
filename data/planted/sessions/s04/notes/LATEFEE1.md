# LATEFEE1

Charge = ROUNDED 3% of outstanding when days past due > 3, else 0. Total due is read but unused (invariance holds).
Amounts are limited to 11 characters by the harness (max 99999999.99), so the charge field
PIC 9(7)V99 cannot overflow (max 2,999,999.9997). No findings.
