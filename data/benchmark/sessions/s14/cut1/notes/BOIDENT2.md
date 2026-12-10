# BOIDENT2

Line 31 tests `WS-CAPITAL-PCT < WS-BO-THRESHOLD` instead of `>`. A partner with capital 10.01% and profit 0% is
reported not a BO; the rule (more than 10%) requires BO. Proven finding. (It also flags partners with < 10% capital,
which the rule allows.)
