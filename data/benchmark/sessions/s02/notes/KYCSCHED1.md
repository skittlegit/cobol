# KYCSCHED1

- Thresholds are correct: H >= 2, M >= 8, else >= 10.
- WS-KYC-DUE has VALUE 'Y' and is never reset to 'N', so every customer is reported due. That's over-inclusive and allowed by the rule, but it's a functional defect: the scheduler can't say "not due".
- WS-YEARS-SINCE-KYC is 9(2), so years above 99 can't be read.
- No findings.
