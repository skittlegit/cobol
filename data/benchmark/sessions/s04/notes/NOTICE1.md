# NOTICE1

- Line 16 `IF NOT (WS-NOTICE-DAYS >= 30)` sets OK = Y when notice is under 30 days: inverted.
- Proven finding: notice and change both on 2027-01-01 (0 days' notice), transaction that day -> new_charge true; both readings (calendar month, 30 days) require false.
- 10 and 29 days' notice give the same defect. With 30+ days the program withholds the new charge, which the rule allows.
