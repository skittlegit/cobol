# OVRLIM1

- 3000-POST-TRANSACTION (line 47-48) is never performed; line 30 is CONTINUE where a PERFORM was meant. WS-POSTED stays 'N' for every run, so nothing posts, which never breaches the limit.
- WS-PROJECTED-BAL / WS-CREDIT-LIMIT are PIC 9(7) with no decimals; the bench refuses paise values (5000.50), so the truncation case cannot be run.
- Runs: within limit, over limit with and without consent, maximum balance vs zero limit -> posted false every time. No findings.
- The sweep reports no unrun statements, but the run shows lines 47-48 are not executed.
