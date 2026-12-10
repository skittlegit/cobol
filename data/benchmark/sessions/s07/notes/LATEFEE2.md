# LATEFEE2

- Charge 2.5% of outstanding when days past due > 2. Day 3 is inside the "start day counted" reading, so a day-3 charge is allowed; days 0-2 give zero.
- Zero outstanding gives a zero charge. Total due is not read, so it is invariant by construction.
- Outstanding over 99999999.99 is refused by the harness's length check.
- 4 runs, no findings.
