# CBTRN02C

My claim (breaks) was based on a latent defect that this program can't reach. The program does not break the over-limit rule as it stands.

- Latent defect: WS-TEMP-BAL is S9(09)V99 (line 187), but ACCT-CURR-CYC-CREDIT and ACCT-CREDIT-LIMIT are S9(10)V99. A projected balance of 1,000,000,000.00 or more would lose its high-order digit in the COMPUTE at line 403, so an over-limit transaction would pass the check at line 407.
- Why it can't be reached: END-OF-FILE is declared with VALUE 'Y' (line 146). The `PERFORM UNTIL END-OF-FILE = 'Y'` at line 202 never runs its body, so no daily transaction is read, validated or posted (lines 203-579 never run).
  - posted is always false, and the rule only forbids posting, so no input can break it. Nothing in the inputs can reach the validation code either.
  - Functionally this is a separate drift: the program posts nothing at all. The rule doesn't catch that.
- 5 runs, including the overflow case: posted = false every time, no findings.
