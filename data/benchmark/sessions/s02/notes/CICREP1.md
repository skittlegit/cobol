# CICREP1

- Line 25-26: past 30 days with no open dispute, the program does CONTINUE, so WS-ACTION stays blank (unmapped). 'BREACH' is never moved anywhere in the program.
- Proven finding: days 31, no dispute -> action blank, where both readings require sla_breached.
- Day 30 gives UPDATE (within_sla). The counted reading would require a breach, but the not-counted reading allows UPDATE, so day 30 is not a finding.
