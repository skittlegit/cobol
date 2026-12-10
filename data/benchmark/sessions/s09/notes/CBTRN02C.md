# CBTRN02C
- 1500-B-LOOKUP-ACCT (line 394) has `CONTINUE` where CardDemo moves XREF-ACCT-ID to FD-ACCT-ID. The READ at 395 runs with an unset key, so every run takes INVALID KEY (397-398, reason 101) and the transaction is rejected.
- Runs confirm it: within and over the limit both give posted=false, and lines 403-418 and 2000-POST never run.
- Not posting is always allowed by over-limit-consent, so there is no rule finding. It is still a functional defect: no transaction can post at all. No input reaches line 403, because the key does not depend on the bound fields.
- Runs: 2.
