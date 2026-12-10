# OVRLIM1

The claim was "breaks": paise truncation in the whole-rupee PIC 9(7) fields.
Testing did not support it. The tools refuse any input with paise
("WS-PROJECTED-BAL holds 0 decimals"), so an over-limit balance of less than a
rupee cannot reach the program. With whole-rupee inputs (1 vs 0,
9999999 vs 9999998, 9999999 vs 0, equal values, and over the limit with
consent) the program never posts over the limit without consent, and no
finding was proven. The claim stays as first written, as TASK.md requires;
the evidence says the program conforms on every input it can read.
