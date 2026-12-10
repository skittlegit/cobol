# BOIDENT3

The binding fixes entity type P and control N, so the C branch (lines 25-26)
and the OTHER branch with its stale 15% threshold (line 33) can't be reached
from any rule input; the sweep's unrun statements stay unrun. Sub-cent
percentages (e.g. 10.001) are refused because WS-OWN-PCT holds 2 decimals.
On the P branch the program flags BO above 10.00 on the larger share, which
matches the 10% rule. No findings.
