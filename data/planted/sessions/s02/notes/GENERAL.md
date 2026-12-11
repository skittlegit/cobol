# Notes across programs

- The tools refuse inputs that do not fit the ACCEPT width of a program field. For example, a PIC 9(9)V99 field accepts at most `99999999.99` (11 characters including the point). They also refuse sub-cent shares such as `10.005` for two-decimal fields, and day or month counts that overflow PIC 9(4) or PIC 99. So the truncation risks I noted in the claims (KYCSY20x 10000+ days, T6R3C 100+ months, INTROLL2 balance + charges) cannot be reached through the tools.
- T6R3C: a gap of 31 or more days always contains a whole calendar month, so "months >= 1" meets the 30-day rule under the start-day-not-counted reading. The bench counts a month from Jan 31 as ending on Feb 28 (clamped).
- No program produced a proven finding.
