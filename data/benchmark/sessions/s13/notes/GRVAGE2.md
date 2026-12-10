# GRVAGE2

- Escalates when check_date - complaint_date > 30 days: the "start day not counted" reading of the 30-day rule in force since 2024-03-07.
- Day counts of 10000 or more are refused by the harness (9(4) field), so the possible wrap-around cannot be tested.
- No findings over 4 runs (31 days, 30 days, leap-year February, 9999 days).
