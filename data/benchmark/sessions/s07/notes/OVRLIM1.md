# OVRLIM1

- Claim was "breaks" on the whole-rupee PIC 9(7) fields (lines 10-11): a balance over the limit by paise would truncate to equal and post.
- The harness refuses such inputs ("WS-PROJECTED-BAL holds 0 decimals, got 5000.50"), so that case cannot be run. Over the inputs the program can read, its logic is correct: over limit without consent -> not posted; at the limit or with consent -> posted.
- 5 runs (3 refused), no findings. **On the evidence my claim is likely wrong**: the program conforms for every input it accepts. The paise gap is a real design limit only if upstream feeds it rounded amounts.
