# INTCOMP1

- The binding feeds outstanding = balance + unpaid and takes unpaid out again, so the base equals the balance exactly. Interest at 36%/12 = 3% depends on the balance alone.
- Input strings are length-checked including the decimal point: unpaid at most "999999.99", outstanding at most 11 characters.
- WS-INT (9(7)V99) can't overflow within the readable range.
- Invariance pairs, including the maximum unpaid charges: no findings.
