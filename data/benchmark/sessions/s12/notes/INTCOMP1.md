# INTCOMP1

Rule no-capitalisation (interest invariant to unpaid charges). The binding feeds
outstanding = balance + charges, and line 22 subtracts the charges, so the base
equals the balance and interest is invariant. The overflow probes (outstanding
> 9(9)V99, charges > 9(7)V99) were refused by the tool because they don't fit
the fields. WS-INT (9(7)V99) truncates interest above about 333M of balance, but
that is the same for every charge amount, so invariance holds. 4 inputs run, no
findings.
