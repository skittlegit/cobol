# CLOSPEN5

- WS-PEN-ENABLED is 'N' (line 10) and nothing sets it, so 2000-PENALTY (lines 26-28) never runs and the penalty is always 0.00.
- Proven finding: 10 elapsed days, 2 weekend days, no holidays, nothing outstanding -> penalty 0.00; the rule requires >= 500 (one calendar day of delay at least).
- Even with the module enabled it would count delay as elapsed - 7 calendar days, with no working-day adjustment. That can't be observed here.
