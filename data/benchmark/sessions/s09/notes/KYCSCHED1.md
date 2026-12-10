# KYCSCHED1
- Line 21 is `CONTINUE`, so 2000-CHECK-DUE (lines 24-38) is never performed and KYC-DUE stays 'N'.
- Proven: high risk at 2 years prints due=false. Medium at 8 and low at 10 fail the same way.
- 2000-CHECK-DUE's thresholds (>= 2/8/10) are themselves correct; the defect is only that it is never called.
- Runs: 4.
