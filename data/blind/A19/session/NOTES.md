# Notes on blind_rules.py

## Versions and dates

Every file in `sources/` quotes only **kyc2025** (RBI Commercial Banks – KYC
Directions, 2025, RBI/DOR/2025-26/169, in force 2025-11-28). The older KYC texts
(kyc2018, kyc2023, kyc2024, kyc2025c) are listed in `documents.md` but quote no
paragraph for any of these rules. So each rule has **one version, effective
2025-11-28**, `source="primary"`, `until=None`. The card documents (cc2022,
cc2024, cc2025) and the secondary 2026 late-payment amendment are about rules
not in `interface.json`, so I did not use them.

## Counting periods (applies to otp-one-year, small-account-period, low-risk-grace)

"One year" / "12 months" from a start day is read in two ways, each its own reading:

- **start_counted**: the start day is day one, so the period ends the day before
  the anniversary. A start on 29 Feb ends on 28 Feb.
- **start_excluded**: the start day is left out (as in the General Clauses Act),
  so the period ends on the anniversary. A start on 29 Feb has 28 Feb as its
  anniversary.

For a 29 Feb start the two readings agree (the first day outside is 1 March).
I did not encode "365 days" as a reading: the text says "year" and "months",
which are calendar units.

## otp-balance-cap (para 25(3))

- If savings_balance + term_balance > ₹1,00,000 and CDD is not done, then `ceased` must be True.
  Exactly ₹1,00,000 does not exceed the cap.
- "All the deposit accounts" includes term deposits, so both balances are
  added. Leaving term deposits out does not fit the words, so I did not encode it.
- Below the cap, or once CDD is done, `ceased` is left as ANYTHING. Other
  conditions (for example the one-year limit) can also stop the account, and
  none of the inputs here covers them. The "until it completes the CDD" limb
  is therefore not encoded as a duty to restart the account.
- Conditions with no input: that the account was opened by Aadhaar OTP e-KYC in
  non-face-to-face mode (assumed true). The cap as a bar on taking new deposits
  is not encoded because there is no new-deposit input.

## otp-credit-cap (para 25(4))

- If fy_credits + credit > ₹2,00,000, then `accepted` must be False. Reaching exactly ₹2,00,000 is allowed.
  `fy_credits` excludes the new credit, as the interface says.
- Accepting a credit is never required, so it is ANYTHING otherwise.
- No input for whether the account was opened by OTP e-KYC (assumed true).

## otp-one-year (para 25(6)–(7))

- Once the year is over and CDD is not done: a deposit account requires
  `close`=True, and a borrowal account requires `debits_allowed`=False. All other
  outputs are ANYTHING, including `close` for a borrowal account and
  `debits_allowed` for a deposit account.
- There are two readings, one for each way of counting the year (see above).
- No input for: whether CDD under paras 26–27 followed "the process in its
  entirety, including fresh Aadhaar OTP authentication" (I take `cdd_done` to
  mean complete CDD), and *when* CDD was done. CDD finished after the year is
  treated as done.
- Not encoded: the general bar in 25(6) on other operations of an account more
  than a year old, such as credits to a borrowal account. There is no output for it.

## small-account-limits (para 28(1)–(3), (iv), proviso to (ix))

- Under (iv), the limits are checked **before** the transaction, including the
  transaction itself:
  - credit: refused if fy_credits + amount > ₹1,00,000. Also refused if
    balance + amount > ₹50,000, unless `govt_credit` is True.
  - withdrawal: refused if month_withdrawals + amount > ₹10,000.
  - Otherwise `allowed` is ANYTHING.
- The Government-credit proviso lifts **only the balance limit** ("this limit
  on balance"). Government credits still count toward the annual credit cap.
- The proviso to (ix) ("may allow withdrawals within the limit ... where the
  limits thereof have not been breached") only permits. So a withdrawal is
  limited only by the monthly limit, even when credits or balance are over
  their caps.
- `valid`: amounts are non-negative, the amount is positive, and `govt_credit` is
  True only for a credit.
- Left out:
  - (ix) bar on foreign remittances: no input for it.
  - A possible reading that leaves earlier Government money out of "balance"
    when a later ordinary credit is checked: the input gives only the total balance.
  - Overdrawing the balance: the text says nothing about it.

## small-account-period (para 28(v)–(vii))

- `operational` must be True:
  - inside the first 12 months ("shall remain operational initially");
  - on any day from 1 April to 30 June 2020, inclusive (vii, which overrides (v) and (vi)).
- From month 13 to month 24, with `ovd_applied`: ANYTHING. The bank "can extend",
  which I read as a choice, not a duty. A stricter reading that makes the
  extension compulsory would only add a narrower reading, and a program that
  meets it also meets this one.
- Without `ovd_applied` after 12 months, or in any case after 24 months:
  `operational` must be False. Para 28 says these are "limitations", and 12 + 12
  months is the most (v) allows.
- There are two readings, one for each way of counting the months.
- No input for "such other periods as the Central Government may notify".
- I did not encode (vi), the review after 24 months: it is a review of the
  provisions, not an outcome for an account.
- The 2020 window falls before this version's effective date, but I kept it
  because it is part of the text. It is in the probes.

## low-risk-grace (periodic updation, sub-paras (1)–(2))

- Applies only to `risk == "low"` customers whose KYC is not updated, on or after
  `kyc_due_date`. Then `transactions_allowed` must be True during the grace. The grace
  ends on the later of (one year from the due date) and 30 June 2026
  ("up to" is read as inclusive).
- There are three readings:
  - `grace_year_counts_due_day` / `grace_year_excludes_due_day`: the time limit
    covers both "allow all transactions" and "ensure the updation". After the grace,
    the output is unconstrained, because the text does not say what follows.
  - `allow_all_transactions_unbounded`: grammatically, "within one year … whichever
    is later" may attach only to "ensure the updation of KYC". On that reading,
    "shall allow all transactions" holds with no end date.
- Medium- and high-risk customers, updated KYC, and days before the due date:
  ANYTHING. This paragraph does not speak to them.
- `valid`: `kyc_updated` cannot be True on a day before the KYC fell due.
- No input for "individual" (the interface assumes it) or for "regular
  monitoring". The sub-para (1) intervals (2, 8 and 10 years) set
  `kyc_due_date`, which is an input, so they are not encoded.

## invariant_to

None of these texts says an output must not depend on a named input, so
`invariant_to` is empty for every rule.
