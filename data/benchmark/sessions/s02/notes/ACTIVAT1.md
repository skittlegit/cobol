# ACTIVAT1

- Seek OTP when days > 30 (not-counted reading); close when working days > 7 (not-counted reading).
- The validity constraint (days >= 30 + working days) means a CLOSE action always follows day 30, so the 7-day branch is never starved.
- Closing a renewed card with dues is not forbidden by the rule (it only stops requiring closure).
- No output for closure_charge is bound, so the "without cost" limb is not tested.
- 6 inputs at the marks and field maximum: no findings.
