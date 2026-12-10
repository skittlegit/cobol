# OVRLIM1

Claim was "breaks" (integer PIC 9(7) fields drop paise, so 1000.50 vs limit 1000.00 would post). The harness refuses every fractional amount for these fields ("holds 0 decimals"), so that case cannot be fed and the claim isn't borne out by any run. With whole-rupee inputs the logic is right: posted only if projected <= limit or consent on file. No findings over 5 boundary runs.

Real-world risk remains: if upstream feeds paise and the ACCEPT truncates them, over-limit-by-paise transactions would post.
