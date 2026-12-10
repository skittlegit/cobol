# CLOSPEN5

Proven finding: elapsed 10 days (2 weekend days, no holidays, nothing outstanding)
→ penalty 0.00, rule requires >= 500. The switch is inverted: WS-PEN-ENABLED VALUE 'Y'
(line 10) but 88 PENALTY-ON VALUE 'N' (line 11), so line 20 never performs 2000-PENALTY.
Even if enabled, 2000-PENALTY counts elapsed - 7 calendar days, which ignores the
seven *working* days; that would over-pay (allowed), not under-pay.
