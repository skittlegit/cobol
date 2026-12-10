# CBACT04C

- My claim (breaks: payments carry a 0% rate, so they don't reduce the interest base) was wrong in practice.
- The drift is at line 191: `IF END-OF-FILE NOT = 'N'` (CardDemo has `= 'N'`). Category records are only processed once EOF is reached, using the last record left in the buffer (the reversals row, balance = -reversals). So the program writes one interest transaction of -reversals x 1.25%, which is never positive.
- Under-charging (or crediting) is within the rule's ceiling, so the rulebook proves no finding: the run gave interest 0.00 for O=1000/P=400 and -15.00 for reversals=1200.
- It's still a serious functional defect: purchases are never charged interest, and with several accounts 1050-UPDATE-ACCOUNT (lines 196/220, 352-370) would run oddly. Those lines can't be reached with the single-account binding.
- Ran 6 distinct inputs, wrote 6.
