# KYCSCHED1
- Line 28: high-risk branch does CONTINUE instead of `MOVE 'Y' TO WS-KYC-DUE`.
- Proven: high risk, 2 years -> due false (rule requires true). Medium (8) and low (10) are correct.
- Years is PIC 9(2): 100+ would wrap, but such inputs don't fit the field.
