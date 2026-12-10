# INTCOMP1

Conforms to no-capitalisation: base = (balance + unpaid) - unpaid = balance, so interest is
invariant to unpaid charges. Separate defect outside this rule: line 25 computes
`base * APR * 1200` instead of `/ 1200`, producing interest 43200x the balance and
truncating in WS-INT PIC 9(7)V99 for balances above ~231.
