Interest base = (balance + unpaid) - unpaid = balance, so interest is invariant to unpaid charges. No findings.
The formula (base * APR) * 1200 is plainly wrong (should divide by 1200) and overflows WS-INTEREST-AMT, but the no-capitalisation rule has no amount reading, only invariance.
A balance+charges of 999,999,999.99 was refused by the harness as too long for WS-OUTSTANDING.
