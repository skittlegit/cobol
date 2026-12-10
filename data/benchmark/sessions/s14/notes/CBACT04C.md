# CBACT04C

- `END-OF-FILE` is initialised to `'Y'` (line 137), so `PERFORM UNTIL END-OF-FILE = 'Y'` (line 188) never runs its body. No interest transaction is ever written, and interest is 0 for every input (confirmed by running it). The rule sets a ceiling, so 0 conforms.
- That is why the sweep never runs lines 189-220 and 1000-1400. No rule input can reach them, because the files are opened and closed and the loop is skipped before anything is read.
- Latent defect: if the loop were live, interest would be summed per category at the disclosure-group rate. Payments sit at 0%, so they add nothing, but they also do not reduce the purchase balance's interest. Interest would be roughly `outstanding x 1.25%` minus only refunds and reversals, which is above the rule's ceiling whenever payments > 0. The CardDemo original has `VALUE 'N'`. Once that is restored, this program needs re-testing.
