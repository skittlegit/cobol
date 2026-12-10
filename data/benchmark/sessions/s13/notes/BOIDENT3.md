# BOIDENT3

- Binding fixes entity type P and control indicator N; ownership = max(capital, profit).
- P branch (line 29) tests > 10.00, which matches "more than 10%". No findings on 10.01 either side, 10.00/10.00, 99.99/100.
- Lines 25-26 (company, > 10.01) and 33 (other, > 15.00) cannot be reached under this binding; they are outside this rule.
- A 3-decimal percentage (10.005) is refused: the field holds 2 decimals.
