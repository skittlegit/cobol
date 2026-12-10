# CICROLL2
- Line 20 `NOT (days <= 30)` leads to UPDATE (within_sla), and days <= 30 leads to BREACH. The labels are swapped.
- At 31 days with no dispute, the program prints within_sla where both countings require sla_breached. Proven.
- The DEFER branch (line 27) cannot be reached: the flag is hard-coded to 'Y'.
- Runs: 4.
