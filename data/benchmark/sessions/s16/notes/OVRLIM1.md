# OVRLIM1

Claim: breaks. 2000-VALIDATE-LIMIT sets WS-VALID = 'Y' (line 41) and the
over-limit-without-consent branch is CONTINUE (line 44), so every transaction
posts. Proven: projected 1, limit 0, no consent -> posted true, required false.
Fields are whole rupees (PIC 9(7)); paise inputs are refused. 3 inputs run.
