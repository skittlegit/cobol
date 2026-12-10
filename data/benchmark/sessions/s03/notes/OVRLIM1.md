# OVRLIM1
- Claim was "breaks" on whole-rupee fields (PIC 9(7)) dropping paise. Testing showed the harness refuses amounts with paise for these fields ("holds 0 decimals"), so that case cannot be run.
- With integer amounts the logic is right: projected > limit without consent -> not posted. No findings in 5 runs (5001/5000, 1/0, 9999999/9999998, equal, with consent).
- The claim looks wrong in hindsight: within the inputs the program can read, it conforms. Left as written, since only the first claim counts.
- Line 26 CONTINUE likely replaced a reset of WS-CONSENT-ON-FILE; consent sticks across a batch, but the binding runs one transaction per run, so it can't be seen.
