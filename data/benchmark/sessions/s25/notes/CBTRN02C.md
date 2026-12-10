# CBTRN02C (over-limit-consent)

- Line 372 reads `IF WS-VALIDATION-FAIL-REASON NOT = 0`; CardDemo's original is `= 0`.
  With a valid card the account lookup (1500-B, lines 394-422) never runs, so the
  over-limit check at line 407 never runs and every transaction is posted.
- Runs: projected 5000.01 / limit 5000.00 and projected 250000.00 / limit 0.00, both
  without consent, both posted = true. The rule requires posted = false.
- `prove` reported the finding but marked it `proven: false`, most likely because
  consent comes from the binding's `assume` (CardDemo keeps no consent record), not
  from the run itself. The program behaviour is still a breach: it never looks at the limit.
- Side effect: because the account is never read, the REWRITE at line 554 hits INVALID
  KEY (lines 556-557 run), and the transaction is still written.
- Lines 373 and 394-422 can't be reached through the binding (the card is always valid).
