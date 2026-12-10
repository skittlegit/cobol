# REFADJ1

- Line 23 `IF WS-REFUND-AMT < WS-CUTOFF` -> CONSENT is backwards: every refund at or above the cutoff is ADJUSTed without consent.
- Proven: limit 0, refund 0.01 -> consent_required false (cutoff 0). The same happens at 5000.01 on a limit over 5 lakh, and 1000.01 on a 1 lakh limit.
- Line 19 also truncates the cutoff (no ROUNDED); with the inversion that only matters at sub-paisa level.
