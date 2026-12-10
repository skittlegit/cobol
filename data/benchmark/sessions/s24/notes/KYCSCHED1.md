# KYCSCHED1

Proven finding: risk medium with 8 years gives due = N, but the rule requires True. Line 31 is inverted (`IF NOT (years >= 8)`). It flags medium-risk customers below 8 years (allowed, since an earlier review is fine) and never flags them at or above 8.

My claim also named the 2-digit years field (line 12). The tools refuse values of 100 or more as too wide for the field, so that part cannot be tested and was not a real finding.
