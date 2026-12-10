# CBACT04C

- Line 213 is `CONTINUE` where CardDemo has `PERFORM 1200-GET-INTEREST-RATE`: the disclosure-group rate is never read.
- I expected DIS-INT-RATE to stay zero (no interest, which is under the ceiling) and claimed "conforms". Running it showed that was wrong: the field is not zero but holds a large negative value (1000.00 outstanding -> interest -8333.33; 1000 outstanding with 400 paid -> -5000.00).
- Because the rate is negative, a credit balance gets **positive** interest. Proven finding: outstanding 0, refunds 0.01 -> interest 0.08, while the ceiling on an adjusted base of at most 0 is 0.00. Any credit-only balance (refunds/reversals/payments exceeding outstanding) charges interest.
- Lines 415-460 (rate lookup paragraphs) are dead in this source; the sweep's coverage list does not show them as never run, which suggests the sweep was not taken on this exact source.
- So my first claim (conforms) was wrong; the program breaks the rule.
