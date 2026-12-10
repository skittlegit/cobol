# REFADJ2

- Cutoff = limit x .01 (truncated to paise), capped at 5000 from WSCUTOFF; CONSENT when refund > cutoff. Truncation only lowers the cutoff, so the program asks for consent at least as often as the rule requires.
- Tried values off the paise grid (limit 99999.99, 499999.99, 0.99) and just over the cap (limit 500000.01, refund 5000.01): no findings.
- A 999,999,999.99 limit was refused as too long for the field.
