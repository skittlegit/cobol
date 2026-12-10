# CLOSPEN5
- 2000-PENALTY has CONTINUE where the delay should be computed; WS-DELAY-DAYS stays 0 so line 28 never pays anything.
- Proven: elapsed 10, weekend 2, holiday 0, nothing outstanding -> penalty 0.00, calendar reading requires >= 500.
- The program also reads no weekend/holiday counts, so even a fixed version would need them to apply the seven-working-day deadline.
