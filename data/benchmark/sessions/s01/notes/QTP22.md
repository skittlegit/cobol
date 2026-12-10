# QTP22

- Lines 22-23 use the old 15% threshold (contribution*100 > 15*capital, profit > 15). The rule in force (since 2023-10-17) is more than 10%.
- Proven finding: capital 10.01%, profit 0 → is_bo false, where true is required. Anything in (10, 15] on either share also gives false (profit 10.01, 12.5/12.5, 15/15).
- Ran 5, wrote 5.
