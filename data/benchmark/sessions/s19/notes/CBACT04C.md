Line 214 reads `IF DIS-INT-RATE = 0` where CardDemo has `NOT = 0`: interest is only computed for zero-rate
categories, so every run writes 0.00 interest (seen at rate_pct 1.25 and 0). Under interest-base (a ceiling)
zero interest is always allowed, so no finding is possible. The drift is still a functional defect (no interest
is ever charged). Lines 196/220/352-370 (1050-UPDATE-ACCOUNT) need a second account or the loop's ELSE leg,
neither of which the binding (one account) can reach.
