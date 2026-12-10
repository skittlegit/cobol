# REFADJ1

Claim: breaks. Line 19 computes the cutoff as WS-CREDIT-LIMIT / .01 (100 x the
limit) instead of x .01, then caps at 5000. For a limit under Rs 5 lakh the
cutoff is too high, so refunds above 1% of the limit are adjusted without consent.
Also, WS-CUTOFF (PIC 9(7)V99) loses high digits for limits >= 100,000, which can
make the cutoff anything from 0 to 5000.

Proven: limit 0.01, refund 0.01 -> ADJUST (consent_required false), required True
(rule cutoff 0.0001). The other inputs (1000/100, 100020/1500, 499999.99/5000) are
the same defect at larger limits. 5 inputs run.
