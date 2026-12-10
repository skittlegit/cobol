# CBTRN02C

- Line 202 `PERFORM UNTIL NOT (END-OF-FILE = 'Y')` inverts the shipped CardDemo loop
  (`PERFORM UNTIL END-OF-FILE = 'Y'`). END-OF-FILE starts 'N', so the loop body never runs:
  no transaction is read, validated or posted. Runs confirm: only 202 then the close paragraphs.
- Against the over-limit rule this is harmless (posted = false is always allowed), so no finding is
  possible, but the program is functionally broken as a posting job.
- Latent: WS-TEMP-BAL is S9(09)V99 while account fields are S9(10)V99, so projected balances
  >= 1,000,000,000 would truncate and could pass the limit check if the loop ever ran.
