# OVRLIM1

- Over the limit without consent -> WS-VALID 'N' -> not posted. WS-CONSENT-ON-FILE is reset on each loop iteration, so consent does not carry over between transactions.
- The fields are PIC 9(7), whole rupees only. The tool refuses paise amounts (100.50), so the overshoot below Rs 1 cannot be tested.
- No findings on 5 runs (1 more refused). Ran 5, wrote 5.
