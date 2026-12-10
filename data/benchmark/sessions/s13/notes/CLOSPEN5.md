# CLOSPEN5

- Penalty = 500 x (elapsed calendar days - 7) when >= 0. The rule's floor is 500 x (calendar days after the 7th working day), which is at most elapsed - 7, so the program always pays at least the floor.
- Header says "pilot - disabled" but WS-PEN-ENABLED is 'Y', so the penalty runs. If it were switched off this would break the rule.
- Largest case: 9999 days -> 4,996,000.00, fits 9(7)V99.
- No findings over 3 valid runs (two inputs, 7 and 8 days with 0 weekend days, are not valid layouts).
