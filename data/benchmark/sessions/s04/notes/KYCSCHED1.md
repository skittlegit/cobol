# KYCSCHED1

- WHEN OTHER (low risk) tests years >= 10 but only does CONTINUE (line 36): low risk is never flagged due.
- Proven finding: low, 10 years -> due N; the rule requires due.
- High (>= 2) and medium (>= 8) are correct.
- Years >= 100 are refused (PIC 9(2)), so they cannot be run.
