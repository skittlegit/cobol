# KYCSYNC3

- Line 18 `WS-DUE-DAY = WS-RECEIPT-DAY - 7` should be `+ 7`. Unsigned PIC 9(5) keeps |receipt - 7|.
- Effect: anything received 7+ days after the 2020-01-01 epoch is OVERDUE on the day it arrives
  (even if uploaded). Over-flagging is allowed by the rule, so no finding.
- Line 26 (OK), never run by the sweep, runs for receipts in 2020-01-01..2020-01-06 with an early
  check date (e.g. 2020-01-01 -> 2020-01-08 gives OK at 7 days, allowed under the not-counted reading).
