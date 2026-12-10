# CBACT04C

- Interest is balance x rate / 1200 per transaction category. Payments (type 02) have a 0% disclosure rate, so line 214 skips them and they never reduce the interest base. Refunds and reversals are negative balances at 15% and do net off.
- Proven finding: outstanding 1000, payments 400 -> interest 12.50, ceiling 7.50.
- outstanding 1000, payments 1000 -> interest 12.50 where the ceiling is 0 (same defect; prove listed one finding).
- Lines 196/220 (second-account update / EOF branch) cannot be reached with a one-account binding: line 220 is dead code inside `PERFORM UNTIL END-OF-FILE = 'Y'`.
