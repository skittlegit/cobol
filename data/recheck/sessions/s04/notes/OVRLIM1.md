# OVRLIM1

Claim was "breaks" (lines 10, 11, 42). The suspicion was that the PIC 9(7)
amounts drop paise, so a balance over the limit by under Rs 1 would be posted.

The test harness refuses any amount with decimals for these fields ("holds 0
decimals"), so that case cannot be run. With whole-rupee amounts the logic is
right: anything over the limit without consent is not posted. 5 runs found
nothing, so on the inputs the harness accepts, the claim was wrong.
