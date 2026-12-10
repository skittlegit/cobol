# CBACT04C
- Line 465: `(TRAN-CAT-BAL * DIS-INT-RATE) * 1200`, should be `/ 1200`. 0.01 outstanding -> 180.00 interest; 1000 -> 18,000,000.00.
- Payments category has 0% (line 214 skips it), so payments never reduce the base; refunds/reversals do get negative interest. Even with `/1200`, outstanding 1000 / payments 400 would charge 12.50 against a 7.50 ceiling.
- Proven finding: outstanding 0.01 -> interest 180.00 (ceiling 0.01).
- Lines 196/220 and 1050-UPDATE-ACCOUNT are not reachable through the binding (single account; the ELSE at 220 is dead because the loop ends as soon as EOF is set).
