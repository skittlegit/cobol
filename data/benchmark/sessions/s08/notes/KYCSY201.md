# KYCSY201

Proven finding: received 2027-01-01, checked 2027-01-09 (8 days), not uploaded → SLA
printed blank ("unmapped"), rule requires overdue = True. Line 18 is `CONTINUE` where
`PERFORM 2000-CHECK-SLA` should be; paragraph 2000-CHECK-SLA (21-29) is dead code.
The paragraph itself (> 7 → OVERDUE) would conform.
