# REFADJ1

- Cut-off = limit x .01 (truncated to paise), capped at 5000; CONSENT when refund > cut-off. Truncation only lowers the cut-off (more consent), which is allowed.
- No findings over 4 runs: limits with paise (1.99, 123456.78, 499999.99, 500000.99).
- The harness passes input text to ACCEPT, so 999999999.99 (12 characters) does not fit the 11-byte limit field.
