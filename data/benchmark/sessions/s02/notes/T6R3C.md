# T6R3C (PROGRAM-ID CMD8L4)

- Lines 12-14: `IF NOT (response = 'N' AND months >= 1)` sets the Ombudsman option. With no satisfactory response this is true only when months = 0, so the result is inverted.
- Proven finding: complaint 2027-01-01, check 2027-02-01 (31 days, 1 month) -> eligible false, where both 30-day readings require true.
- The program also counts whole calendar months, while the rule in force says 30 days. That only matters for month-length edge cases, and the inversion hides it anyway.
