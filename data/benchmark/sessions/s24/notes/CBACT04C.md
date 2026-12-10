# CBACT04C

Proven finding: outstanding 9999.00 with payments 9999.00. The adjusted base is 0, so the ceiling is 0.00, but the program charges 0.55.

Why: interest is computed per category balance. The payments category has rate 0, so line 214 skips it, and payments never reduce the interest base. Line 465 also computes `bal / rate / 1200` instead of `bal * rate / 1200`. That makes interest far smaller than intended, so most inputs stay under the ceiling. The breach only shows when payments (and the rest) wipe out the base.

The binding's assume fixes rate_pct at 1.25.
