# CLSRUN7

- The rule in force (2025, para 19) pays Rs 500 per calendar day after the seventh working day. The program pays 500 x (working days - 7).
- Once the delay contains a weekend for every possible start weekday, the program underpays. Proven: elapsed 20, weekend 6, holidays 0 gives 3500 where at least 4500 is due. Also elapsed 21/6/0 gives 4000 where at least 5000 is due.
- Outstanding dues are not read. The binding assumes 0, so inputs with dues are the same program run.
