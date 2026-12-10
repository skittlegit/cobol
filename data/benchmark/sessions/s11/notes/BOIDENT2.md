# BOIDENT2

- Lines 31-32 test `capital > 10 AND profit > 10`; the rule (para 5(iv)(b)) is capital OR profits.
- Proven: capital 10.01 / profit 0.00 -> is_bo N (required Y). Also seen: 0.00/10.01, 100.00/10.00 -> N.
- Both above 10 -> Y, as expected.
