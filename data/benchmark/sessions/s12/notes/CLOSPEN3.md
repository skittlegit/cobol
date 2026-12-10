# CLOSPEN3

Rule closure-penalty, 2025 version (per calendar day only). Lines 31-34 reduce
to delay = working days - 7, so the penalty accrues per working day even though
the header says calendar days. When weekend days must fall after the seventh
working day, the calendar delay is larger. Proven: 15 elapsed, 5 weekend, 0
holiday gives a program penalty of 1500, but the floor is 2000. Other inputs
whose layouts force trailing weekends (16/6, 23/8, 30/10) are written as well.
