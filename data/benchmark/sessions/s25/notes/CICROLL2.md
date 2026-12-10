# CICROLL2 (cic-update)

- `WS-CIC-UPDATE-FLAG` has VALUE 'Y', but the 88 `CIC-UPDATE-ON` is VALUE 'N', so line 16
  is always false and line 27 moves DEFER: the printed action is always 'deferred'.
- 'deferred' isn't an allowed action under either reading. `prove` gave a proven
  finding for days 0 with an open dispute (needs 'hold'). Any settled case also needs
  within_sla/sla_breached.
- The sweep reported no unrun statements, but by the logic lines 17-25 can't run.
