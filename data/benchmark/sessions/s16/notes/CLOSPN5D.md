# CLOSPN5D

Claim: breaks. The penalty module is gated on WS-PEN-ENABLED (line 10, VALUE 'N',
never changed), so line 20's IF is always false and lines 26-29 never execute.
Penalty prints 0.00 for every input.

Proven: elapsed 10, weekend 2, holiday 0, outstanding 0 -> penalty 0.00, required
>= 500 (per calendar day). Longer delays (12/4, 20/6, 9999/2857) are the same defect.
Note the formula in 2000-PENALTY (elapsed - 7, calendar) would also be wrong were
it enabled: it ignores weekends/holidays, but it over-charges, which is allowed.
4 inputs run.
