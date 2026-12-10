# CICREP1

- The ELSE branch at lines 27-28 is `CONTINUE`. When there is no dispute and 30 days or fewer have passed since settlement, WS-ACTION stays blank ("unmapped"). The binding expects UPDATE (within_sla), but nothing ever sets it.
- Proven at day 0. Days 0-30 all fail. Day 30 also fails the "start day counted" reading, which wants sla_breached.
- The HOLD and BREACH branches are correct.
