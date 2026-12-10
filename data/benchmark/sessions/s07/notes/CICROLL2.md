# CICROLL2

- `<= 30` -> within_sla, else sla_breached: the "start day not counted" reading. Dispute open -> hold, checked first.
- Line 27 (DEFER) is unreachable: WS-CIC-UPDATE-FLAG has VALUE 'Y' and is never changed or read from input. No rule input can enter it.
- 4 runs, no findings.
