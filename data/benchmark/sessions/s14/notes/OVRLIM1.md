# OVRLIM1

- `3000-POST-TRANSACTION` is only `CONTINUE`, and nothing ever sets `WS-POSTED` to 'Y', so posted is always false. That conforms to the over-limit rule but means the program never posts anything, which is a functional defect outside the rule.
- The fields are PIC 9(7) (whole rupees). Inputs with paise are refused, so the lost-paise comparison (5000.50 vs 5000.00) cannot be tested.
