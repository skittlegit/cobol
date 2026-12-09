# Notes on `blind_rules.py`

## General choices

- **Dates.** cc2022 applies from 2022-07-01 (para 1(b)). A change between
  cc2022 and cc2024 applies from 2024-03-07. cc2025 and kyc2025 apply from
  2025-11-28. kyc2018 content applies from 2018-07-12, kyc2023 from
  2023-10-17, and kyc2024 from 2024-11-06. Para 9(b)(ii) (no-capitalisation)
  applies from 2022-10-01 under FAQ Q7.
- **When a version is new.** A new version starts only where what the rule
  requires changes. A re-issue with the same requirement (for example
  cc2025, which repeals the 2022 MD) does not start a new version. Neither
  does a new Explanation that only refines a fact an input already captures.
  The earlier version of a rule with two versions has `until` set to the day
  before the later one starts.
- **One-sided rules.** Each rule constrains only what the text requires or
  forbids. A larger penalty, an earlier flag, consent sought when not needed,
  or a lower TAD or interest is allowed.
- **Deadline flags** (`overdue`, `sla_breached`, `eligible`) are required
  once the period has passed. Before that they are unconstrained, because an
  early flag counts as "an earlier review".
- **Counting periods.** For "within N days from X", one reading counts the
  difference of the dates, so day N is the last day in time. The other
  reading counts the day of X as day 1, so the period ends a day earlier.
  Where the text says "more than N days", the same two counts apply. A rule
  is broken only when every reading is broken, so in practice the more
  lenient count decides.
- **Late-charge secondary amendment (2027-04-01).** As reported, the
  amendment requires the same thing as the current para 23(5): late charges
  only when more than three days past due, counted from the due date, and
  only on the amount outstanding after the due date. Since what the rule
  requires does not change, there is **no version** built on it, so no
  `source='secondary'` version exists.

## Rules

### card-activation (CC-06a-vi), one version from 2022-07-01
- If the card is not activated and consent has not been sought,
  `seek_consent` must be True once `days_since_issue > 30` (difference
  reading) or `>= 30` (issue day counted as day 1).
- If consent was sought and not given, `closure_charge` must be 0 ("without
  any cost"). `close` must be True from the 7th working day after seeking
  (difference reading), because the deadline day is the last chance to
  close. Under the inclusive reading, where the day consent was sought is
  working day 1, `close` must be True from working day 6.
- For a renewed or replaced card with `dues > 0`, closure is not required
  ("subject to payment of all dues").
- Not encoded: whether closing before the deadline, or after consent is
  given, is barred. The text does not say, so those cases are left
  unconstrained.
- The cc2025 Explanation (PIN generation, IVR and the like count as
  activation) is folded into `activated`. It is not a new version.

### unsolicited-penalty (CC-06a-iv), one version from 2022-07-01
- `reversed >= charges` and `penalty >= 2 × charges`. Because all the
  charges must be reversed, "twice the charges reversed" is at least twice
  the charges.
- Not encoded: Ombudsman compensation, which the text does not let us
  compute, and "forthwith", which has no timing input.

### over-limit-consent (CC-06b-v), one version from 2022-07-01
- If `projected_balance > credit_limit` and there is no consent,
  `posted` must be False. A balance equal to the limit is not a breach.
- The cc2022 wording "without seeking explicit consent" could be read as
  "merely seeking is enough". I did not encode that reading. It is not
  reasonable, cc2025 confirms that prior consent must be obtained, and there
  is no input for "sought". cc2025's enable/disable option and overlimit
  charges have no inputs or outputs.

### closure-penalty (CC-08a), two versions: 2022-07-01 and 2024-03-07
- Working days elapsed = `elapsed_days − weekend_days − holiday_days`.
  Closure is due by the 7th working day. If `outstanding > 0`, no penalty is
  required.
- cc2022 says "₹500 per day of delay", which has two readings: a working day
  of delay (`500 × (working − 7)`) or a calendar day of delay. cc2024 says
  "per calendar day", so it starts a new version with only the calendar
  reading.
- The calendar delay depends on where the weekends and holidays fall, and
  the inputs give only counts. I therefore use the smallest calendar delay
  consistent with the counts. The code tries every weekday for the first
  day, keeps those that give `weekend_days`, and puts holidays as early as
  possible. This is a lower bound, so it never reports a false breach, and it
  is never smaller than the working-day delay. The penalty counts the day of
  the check as a day of delay.
- No input: the cc2025 Explanation, which excludes the days the cardholder
  takes to clear dues. Because it has no input, cc2025 is not a new version.
  Also not encoded: whether the day of the request counts as a working day.

### dormant-closure (CC-08b), one version from 2022-07-01
- There are four readings: "more than one year" read as past the
  anniversary or as more than 365 days, times the 30-day reply window ending
  on day 30 or day 29.
- `intimate` must be True when the card is dormant and has no valid
  intimation. A valid intimation is one sent while the card was already
  dormant.
- `close` must be False with no valid intimation, or inside the reply
  window. It must be True once the window has passed with no reply and no
  dues. A reply leaves `close` unconstrained, because its content is
  unknown. Dues leave it unconstrained too.
- Not encoded: the CIC update within 30 days of closure. The cc2025
  definition of "used" is folded into `last_used`.

### no-capitalisation (CC-09b-ii), one version from 2022-10-01 (FAQ Q7)
- `interest` is invariant to `unpaid_charges`. When `balance == 0`,
  interest must be 0.
- There is no rate input, so the amount of interest is otherwise
  unconstrained.
- cc2024 and cc2025 have the same requirement. cc2025 adds "or any other
  charges", but there is no output for those.

### late-charge (CC-09b-v), one version from 2022-07-01
- The charge must be 0 when `days_past_due <= 3`, or `<= 2` under the
  reading where the due date is day 1. It must also be 0 when
  `outstanding == 0`.
- `charge` is invariant to `total_due`, because it is levied only on the
  amount outstanding after the due date.
- There is no rate input. CIC reporting is not encoded. For the 2027
  secondary amendment, see the general notes above.

### interest-base (CC-09b-vi), one version from 2024-03-07
- The text first appears in cc2024, so there is no earlier version.
- `interest <= rate% × max(0, outstanding − payments − refunds − reversals)`,
  rounded half-up to the paisa.
- No input: the cc2025 day-wise "as and when credited" adjustment.

### charge-change-notice (CC-09b-vii), one version from 2022-07-01
- The new charge may apply only if `txn_date >= change_date` (prospective)
  and `txn_date` is at least one month after `notice_date`. Otherwise
  `new_charge` must be False.
- "One month" is read as the same day of the next calendar month, clamped to
  the month end, or as 30 days.
- No input: whether the change is to the cardholder's disadvantage. That
  matters only for the right to surrender the card free.

### interest-free-period (CC-10a), one version from 2022-07-01
- `due_date >= statement_date + 14 days`.
- I considered counting the sending day as a payment day (13 days) and
  rejected it. No input: the date of receipt, as opposed to sending.

### bill-dispute (CC-10b), one version from 2022-07-01
- If not explained, `overdue` must be True after 30 days (difference
  reading) or from day 30 (complaint day counted as day 1).
- Once explained, `overdue` is unconstrained, because we do not know when
  the explanation was given.

### refund-cutoff (CC-10h), one version from 2022-07-01
- `consent_required` must be True when `refund > min(1% × limit, ₹5000)`.
  "Beyond" is read as strictly greater.
- The interface describes the adjustment as against "another loan or credit
  facility". The text says "adjust credit amount", so I treat that as
  covered.
- No input: e-mail/SMS consent within 7 days, and reversal to the bank
  account.

### total-amount-due (CC-03a-xxi), one version from 2024-03-07
- The definition is absent from cc2022.
- `tad <= max(0, debits − credits)`. An overstated TAD is the breach.

### grievance-ombudsman (CC-26c), two versions: 2022-07-01 and 2024-03-07
- cc2022 says "one month", read as a calendar month or as 30 days. cc2024
  says "30 days", read with the difference or the inclusive count.
- `eligible` must be True after the period. Before it, `eligible` is
  unconstrained, because treating the complainant as free to approach the
  Ombudsman is kinder to them.
- cc2025 adds that a customer may go to the Ombudsman at once on a
  rejection or an unsatisfactory response. There is no input for whether a
  response was received, and the encoding before 30 days is already
  unconstrained. So it is not a new version.

### cic-update (CC-12b), one version from 2022-07-01
- If a dispute is open, `action` must be `hold`, because disclosure of a
  default is allowed only after the dispute is settled.
- Otherwise, `action` must be `sla_breached` after 30 days (or from day 30
  under the inclusive count). Before that, it must be `within_sla`, or
  `sla_breached` as an early flag. `hold` without a dispute is not allowed.
- No input: the notice before reporting. cc2024 changed that notice, but
  not this record.

### kyc-periodic-updation, one version from 2018-07-12
- `due` must be True when `years_since_kyc` reaches 2 (high risk), 8
  (medium) or 10 (low).
- None of the later amendments changes when updation falls due. These are
  the risk-based approach (kyc2023) and "from opening / last updation"
  (2023-04-28). They also include the 2025-06-12 grace period for low-risk
  individuals, which runs to one year after the due date or 2026-06-30, and
  has no input for "individual".

### bo-partnership, one version from 2023-10-17
- `is_bo` must be True when `capital_pct > 10` or `profit_pct > 10`.
  Otherwise it is unconstrained, because control "through other means" has
  no input.
- The kyc2018 and kyc2025c excerpts contain only the preamble, so the
  pre-2023 threshold is not in the sources and there is no earlier version.
- The kyc2023 annex records that sub-clause 3(a)(iv)(b) was changed and an
  Explanation on control was added from 2023-10-17. The kyc2025 text carries
  that Explanation, so I date its wording from 2023-10-17. This is an
  inference.
- No input: acting together or through juridical persons. These are assumed
  to be reflected in the percentages.

### ckycr-update, one version from 2024-11-06
- The 7-day duty was inserted by circular 49 of 2024-11-06 (kyc2025c
  footnote 148). The kyc2018 excerpt has no such duty.
- `overdue` must be True if the record is not uploaded after 7 days, or from
  day 7 under the inclusive count.
- No input: any other period notified by the Central Government.

### ovd-list, one version from 2025-11-28
- Only kyc2025 has the list. The kyc2018 and kyc2025c excerpts are the
  preamble, and nothing dates the list earlier.
- The definition says "means", so I treat the list as exhaustive:
  `accepted` must be True for the six listed documents and False for the
  rest.
- Left out: the provisos, which are cut off after "Provided that,". This
  includes any deemed-OVD treatment of utility bills, which in any case
  covers address only, not identity.

### sanctions-screening, one version from 2025-11-28
- The text appears only in kyc2025.
- `blocked` must be True for either UNSC list (1267/1989/2253 and 1988).
  `other-list` and `none` are unconstrained.
- No input: the lists in the Schedules to the 2007 Order (para 56(2)), which
  `other-list` cannot tell apart, and daily verification.
