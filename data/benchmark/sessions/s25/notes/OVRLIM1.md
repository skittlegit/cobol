# OVRLIM1 (over-limit-consent)

- WS-VALID starts 'N' and 2000-VALIDATE-LIMIT only ever moves 'N' to it (line 41 is a bare
  CONTINUE, where `MOVE 'Y' TO WS-VALID` presumably belonged). 3000-POST-TRANSACTION
  (lines 30, 48) never runs, so nothing is ever posted.
- Never posting can't breach the limit, so the rule holds. No findings, including
  within-limit and consented over-limit transactions, which are wrongly refused.
- Amount fields are whole rupees (PIC 9(7)), so paise inputs don't fit.
