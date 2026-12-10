# INTCOMP1

- Base = outstanding - unpaid fees + credits (credits 0). With outstanding = balance + unpaid charges, the base is the balance, so interest does not depend on unpaid charges (the invariance the rule checks).
- WS-INT (9(7)V99) overflows when base x 3% >= 10,000,000 (base > ~333 million), but that truncation depends on the balance only, so the invariance still holds.
- The harness passes the input text to ACCEPT, so text length must fit the field: unpaid charges up to "999999.99", balance + charges up to 11 characters.
- No findings over 7 runs, including invariance pairs at 0.01, 99999.99 and 500,000,000.
