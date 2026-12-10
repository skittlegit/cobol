# CLOSPEN5

- Penalty = 500 * (elapsed - 8) calendar days. The seventh working day is at the earliest calendar day 9 (every 7-day run contains a weekend), so the rule's minimum delay is at most elapsed - 9: the program always pays at least as much.
- WS-PEN-ENABLED is 'Y' despite the "PILOT - DISABLED" header, so the penalty runs.
- Max field (9999 days) fits the penalty PIC 9(7)V99. No findings.
