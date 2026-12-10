# REFADJ1

- Cutoff = min(limit x 0.01 truncated to paise, 5000); consent when refund > cutoff. Truncation only lowers the cutoff, so the program asks for consent at least whenever the rule requires it.
- Tried sub-paisa cutoffs (limit 99999.99 -> 999.9999, limit 0.99 -> 0.0099) and the 5000 cap boundary: no findings.
- Limit strings are capped at 11 characters (the tool refused 999999999.99).
