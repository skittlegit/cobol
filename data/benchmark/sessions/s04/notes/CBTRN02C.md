# CBTRN02C

- Line 211 posts only when WS-VALIDATION-FAIL-REASON = 1, but a valid transaction leaves it 0 (CardDemo's original tests = 0). So 2000-POST-TRANSACTION (line 212 onwards) is unreachable: nothing posts, which never breaches the over-limit rule (posting within the limit is "anything").
- WS-TEMP-BAL is S9(09)V99 while the account fields are S9(10)V99, so a projected balance >= 1,000,000,000 is truncated high-order at line 403 and could pass the limit test at 407; tried 1,000,000,005 vs limit 5000 and 2,000,000,000 vs limit 1. Still no posting, because of line 211.
- 4 inputs proved: no findings. Lines 212 and 425-579 cannot be reached by any input.
