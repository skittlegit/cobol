# REFADJ2

- Line 20 is a bare `CONTINUE` where the cutoff (limit x WS-CUTOFF-PCT) should be computed. WS-CUTOFF stays 0, so the cap test at line 21 is never true and line 22 can't be reached by any input.
- As a result every refund above 0.00 gets CONSENT. That over-asks, which the rule allows, so no findings. It is still a functional defect: small refunds are never auto-adjusted.
- The tool refused credit limit 999999999.99 as too long for WS-CREDIT-LIMIT.
- Ran 5 accepted inputs (1 refused), wrote 5.
