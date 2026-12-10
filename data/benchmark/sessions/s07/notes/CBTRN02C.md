# CBTRN02C

- 1500-VALIDATE-TRAN (lines 372-376) does CONTINUE in both arms; CardDemo performs 1500-B-LOOKUP-ACCT when the xref lookup passes. So the limit test (line 407) and the expiry test never run, and nothing is ever rejected (lines 214-215 never run in the sweep).
- Runs: projected 5001 / limit 5000, no consent -> posted. Projected 1.00 / limit 0 -> posted. The rule requires not posted.
- prove reports the finding as `proven: false`. Most likely this is because consent is a binding assumption (CardDemo has no consent record), not something the program reads. The program's behaviour still breaks the rule for every over-limit input.
- Side effect: since the account record is never read, the REWRITE in 2800 hits INVALID KEY (lines 556-557 run).
