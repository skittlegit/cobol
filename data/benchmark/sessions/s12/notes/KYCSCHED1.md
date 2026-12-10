# KYCSCHED1

Rule kyc-periodic-updation. Line 27 `IF NOT (years >= 2)` inverts the high-risk
test. Proven: high risk at 2 years gives due=false, but the rule requires true.
Every high-risk customer at 2 or more years is missed, and high-risk customers
under 2 years are flagged early, which is allowed. The medium (>= 8) and low
(>= 10, via WHEN OTHER) tests are correct. 6 inputs run.
