# CBACT04C

- Line 465 divides by 1199, not 1200: 10000.00 at 15% p.a. gives 125.10 against a ceiling of 125.00.
- Payments are held in category 02, and the disclosure group gives that category a 0% rate. Line 214 skips it, so payments never lower the interest. Example: outstanding 1000 and payments 1000 still produce 12.51 of interest, where the rule allows at most 0.
- `prove` reports one finding per call. A single run of 10000/4000 was proven on its own (125.10 against at most 75.00).
- Lines 196 and 220 (1050-UPDATE-ACCOUNT) cannot be reached with a single account: the loop condition is tested before the body, so the EOF branch never runs.
