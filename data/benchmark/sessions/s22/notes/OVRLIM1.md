# OVRLIM1

Claim was "breaks", based on the integer PIC 9(7) balance/limit fields
dropping paise. The harness refuses amounts with decimals for this program
("WS-PROJECTED-BAL holds 0 decimals"), so that drift cannot be exercised.
With whole-rupee inputs the program rejects every over-limit transaction
without consent (line 42-44) and posts everything else: no finding in 10
runs. The claim looks wrong in hindsight; the program conforms on every
input it can read.
