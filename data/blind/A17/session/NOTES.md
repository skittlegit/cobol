# Notes on `blind_rules.py`

Shared conventions:

- **Readings are alternatives.** A program breaks a rule only when it breaks every reading. So each reading below is one reasonable way to count the period.
- **Counting days and months.** Under General Clauses Act s.9, the first day is excluded when a period runs "from" or "of" a day. Each rule has one reading that follows this and one that counts the start day as day 1. A "month" is a calendar month. When the start date's day does not exist in the target month, it is clamped to that month's last day (31 Jan + 3 months = 30 Apr; 30 Nov 2019 + 3 months = 29 Feb 2020).
- **Rules are one-sided.** Where the text only forbids something, the other side is `ANYTHING`.
- **Secondary source.** The amendment of 2026-04-27 covers card para 23(5) (late payment charges). None of these three rules uses it, so no version here has `source="secondary"`. The FAQ date for card para 9(b)(ii) is also unused.

## ckycr-upload (KYC-ckycr-upload)

**Version 2024-11-06** (only version). Text: the RE "shall capture customer's KYC records and upload onto CKYCR within 10 days of commencement of an account-based relationship" (kyc2025c, clause (b) of the CKYCR paragraph). kyc2025 sub-para (2) repeats it word for word, apart from "REs" becoming "the bank". The requirement does not change, so there is no 2025-11-28 version.

- **Effective date.** This is a judgement call. The 10-day limit is not in kyc2018: para 57 there sets no deadline and stops at "the following steps:". The limit first shows up in the excerpts in kyc2025c, and the footnote that would date it is not reproduced. Two amending circulars fall between those texts: kyc2023 (2023-10-17) and kyc2024 (2024-11-06). I chose 2024-11-06 because, as far as I know, that circular rewrote the CKYCR paragraph, including the 10-day upload. That knowledge comes from outside the given files. If the footnote names the 2023-10-17 circular instead, change `effective` to 2023-10-17.
- **No kyc2018 version.** Para 57 sets no deadline, so it puts no constraint on `overdue`. It is listed in `omitted`.
- **Readings:**
  - `ten_days_excluding_opening_day`: the upload is in time through `opened_date + 10`. Overdue from `opened_date + 11`.
  - `ten_days_including_opening_day`: the opening day is day 1, so the last day is `opened_date + 9`. Overdue from `opened_date + 10`.
- **Output.** `overdue` is set exactly in both directions, since it is a statement of fact:
  - True when not uploaded and `check_date` is past the last day.
  - False before then.
  - False once uploaded. The interface has no upload date, so a late upload that has since been made cannot be flagged.
- **Accounts opened before 2024-11-06.** `overdue` is left unconstrained (`ANYTHING`), because the text does not say whether the limit applies to relationships that began before it took effect.
- **Valid inputs:** `check_date >= opened_date`.
- **No input for:**
  - whether the records were "captured", as distinct from uploaded;
  - the date of the upload.

## stale-instrument (KYC-stale-instrument)

**Version 2018-07-12** (only version). Text: payment of cheques, drafts, pay orders or banker's cheques "presented beyond the period of three months from the date of such instruments, shall not be made". The same text appears in kyc2018 para 59, kyc2025c para 58 and kyc2025 para 67. The kyc2018 content is treated as in force from 2018-07-12, as `documents.md` directs.

- **Readings:**
  - `three_calendar_months_excluding_instrument_date`: payable through `add_months(instrument_date, 3)` inclusive.
  - `three_calendar_months_including_instrument_date`: the last day is one day earlier.
- **Output.** Past the last day, `pay` must be False. Within the period, `pay` is `ANYTHING`: the rule forbids late payment but never requires payment, which may be refused for other reasons.
- **Left out:**
  - A 90-day reading. "Month" means a calendar month, and 90 days is not a reasonable reading of "three months".
  - Post-dated instruments presented before their date. This rule does not cover them, so they are unconstrained.
- **No input for:**
  - the instrument type (assumed to be one of the four listed);
  - who presents it. kyc2025 says "if the customer presents them", but the earlier texts have no such condition.

## terms-change-notice (CC-terms-change)

**Version 2022-07-01** (only version). Text: terms may be altered, but "30 days' notice of the change shall be given"; "after the notice period of 30 days, the cardholder would be deemed to have accepted the terms". The same text appears in cc2022 para (f), cc2024 (unchanged) and cc2025 para 79. The effective date comes from cc2022 para 1(b).

- **Readings:**
  - `after_30_days_excluding_notice_day`: the notice period is `notice_date+1 .. notice_date+30`, and the new terms may apply from `notice_date + 31`.
  - `after_30_days_including_notice_day`: the notice day counts as day 1, or equivalently the change takes effect 30 days after notice. The new terms may apply from `notice_date + 30`.
- **Output.** Before that day, `new_terms` must be False. This includes transactions before the notice itself. After it, `new_terms` is `ANYTHING`, because the text allows the changed terms but does not require them.
- **Notice given before 2022-07-01.** The 30-day bar still applies to transactions dated after the rule took effect. Probes cover this case.
- **No input for:**
  - whether the cardholder withdrew;
  - whether the change was notified "through all the communication channels available";
  - whether the change favours the cardholder. A favourable change applied early would be kinder than the text requires, but there is no input to tell such changes apart, so every change is treated as needing the notice period.
