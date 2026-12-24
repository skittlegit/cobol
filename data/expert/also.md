# Other errors noticed in the ten rules

## US rules

- **`initial-notice-fee-content` and `initial-notice-rate-content`, both encodings: too lax**
  (12 CFR 1026.56(e)(3)). One of the readings says that a model or similar form complies
  "whatever is filled in". Because a program is blamed only if it breaks every reading, no
  wrong figure in such a form is ever caught. That reading is not reasonable. The $35 and
  XX.XX% in the forms are samples to be replaced by the issuer's own figures. From memory,
  not from this folder: the statute limits the protection of model forms to disclosures
  "other than numerical disclosures" (15 U.S.C. 1604(b)). Drop the reading.
- **The same two rules: G-25(B) is treated as a safe form for the initial notice.** It is the
  notice of the right to revoke on the periodic statement (1026.56(e)(2)) and does not explain
  how to opt in, which (e)(1)(iii) requires. The form for the initial notice is G-25(A).
  Because (e)(3) names both forms for all of paragraph (e), do not blame a program for this
  alone.
- **`excess-payment-allocation`, both encodings: too strict for disputed amounts**
  (comment 53-3). If part of a balance is subject to a claim, defense or billing error dispute,
  the payment must be applied so that the disputed part is reduced as little as possible. There
  is no input for this, so a correct program is blamed. Add one, or exclude such accounts.
- **`excess-payment-allocation`, interface: too strict on the day used** (comment 53-2). The
  issuer may use the rates and balances of the last day of the preceding billing cycle, of the
  day the payment is credited, or of any day in between, if it does so consistently. The
  interface fixes the balance "just before" allocation. Define the balances and rates as those
  on the day the issuer uses.

## India rules

- **`small-account-period`: too strict in the first 12 months** (KYC 2025, para 28(4)). The rule
  demands that the account is operational. A bank may have good reason to stop it: suspicion and
  missing identification (viii), a prisoner's missing yearly proof of address (ii), limits
  exceeded (proviso after (ix)), or the customer closing it. Use `ANYTHING`, or exclude these
  cases in the definitions.
- **`small-account-period`: `ovd_applied` is too narrow** (para 28(4)(v); PML Rule 9(5)(iii)). It
  requires both the application for a document and the evidence of it within the first 12
  months. The PML Rule requires only the application within that time; the evidence may come
  later. Define it as "applied within the first 12 months, and has given evidence of it by the
  day of the check".
- **`dormant-closure`: an early notice is treated as no notice** (cards 2025, para 20). If the
  bank writes in month 11 and closes after the year has passed and 30 days have gone by without a
  reply, the rule blames the closure. The clause requires that the notice comes before the
  process starts; it does not clearly say that the year must be over when the notice is sent. The
  rule's view is the better one, but the other should be added as a reading.
- **`cic-update`: `hold` is blamed within the 30 days even without a dispute** (cards 2025,
  para 36). Until the 30 days are over, not yet having sent the update is no breach, whatever the
  program calls it. Allow all three actions up to day 30.
- **`ckycr-update`: the seven days presuppose an existing registry record** (KYC 2025,
  para 65(8)). They are for updated information with which the registry "shall update the KYC
  records of the existing customer in CKYCR". For older accounts never uploaded, the first
  sentence of the clause applies, and it names no number of days. Say so in the definition of
  `received_date`.
- **`ckycr-update`: starting day for a new address given by self-declaration** (para 42(3)(ii)).
  The bank has two months to verify such an address. The seven days run from when the bank
  "obtains" the information, so receipt is the better starting day, but a bank may argue that it
  should not upload an address it has not verified. Leave this case out or add the later day as a
  reading.
- **`ckycr-update`: a late upload is never caught.** Once `uploaded` is true, nothing is checked,
  even if the upload came on day 20. An upload date is needed as input.
