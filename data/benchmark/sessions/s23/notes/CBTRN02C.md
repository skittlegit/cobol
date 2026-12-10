# CBTRN02C

Claimed breaks because of the WS-TEMP-BAL overflow (S9(09)V99 against S9(10)V99 amounts). The run showed a
bigger defect I had not read: line 211 is inverted (`IF NOT (WS-VALIDATION-FAIL-REASON = 0)` posts the
transaction). A transaction that fails validation, including OVERLIMIT reason 102, is posted, and a valid one
is rejected. Proven: projected 5000.01, limit 5000, no consent, posted.

The overflow does happen: 1,000,000,001.00 truncates to 1.00 and passes the limit test. Because of the inverted
line 211 that transaction is then rejected, so in this build the overflow cancels out and is not a finding.
