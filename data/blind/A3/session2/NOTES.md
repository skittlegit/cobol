# Notes on blind_rules.py

## bo-partnership (KYC-bo-threshold)

**Versions**
- 2018-07-12 (kyc2018, 3(a)(iv)(b)): a natural person with **more than 15%** of capital or profits is a beneficial owner.
- 2023-10-17 (kyc2023 Annex item II; wording from kyc2025c footnote 8): the threshold drops to **more than 10%**, and a control limb is added ("or who exercises control through other means").
- kyc2025 (2025-11-28) repeats the 2023 text word for word in substance, so there is no new version. The 2023 version stays current and cites both documents.

**Readings chosen (one per version)**
- "More than" is strict. Exactly 15% (or 10% from 2023) is not over the threshold. The trust clause next to it says "15% or more", which shows the drafters used "more than" on purpose.
- "Capital or profits" is read as either measure: going over the threshold on capital alone, or on profits alone, is enough. I found no other reasonable reading, such as adding the two together.
- Above the threshold: `is_bo` must be True.
- At or below the threshold: `is_bo` is unconstrained. From 2023, a person below the threshold can still be a beneficial owner through control by other means, and there is no input for control. In 2018, naming an extra beneficial owner is over-compliance (extra due diligence), and the one-sided rule allows that. One effect: a program that applies the 10% threshold before 2023-10-17 is not flagged. A program that applies 15% after that date is flagged for holdings in (10, 15].

**Conditions with no input**
- "Whether acting alone or together, or through one or more juridical person": the pct inputs are taken to be the person's total holding, direct and indirect.
- The control limb and its Explanation (from 2023).
- The Explanation that names the senior managing official as beneficial owner when no natural person is identified. There is no input for the position a person holds.

**Validity:** both percentages must be between 0 and 100.
**Probes:** every combination of 0, 9.99, 10, 10.01, 14.99, 15, 15.01, 50 and 100 for the two inputs.

## ovd-list (KYC-ovd-list)

**Versions**
- 2018-07-12 (kyc2018, 3(a)(xiv)): passport, driving licence, Voter ID (ECI), NREGA job card, NPR letter. This text has no Aadhaar and no deemed-OVD proviso.
- 2019-05-29: proof of possession of an Aadhaar number is added (kyc2025c footnote 17, "Inserted vide ... May 29, 2019").
- 2020-01-09: the deemed-OVD proviso (b) for proof of address, which covers the utility bill, is dated by kyc2025c footnote 18 ("Amended vide ... January 9, 2020"). "Amended" suggests an earlier form existed after 2018-07-12, but that form is not in the files. So I date the proviso from 2020-01-09 and left it out of the 2019 version.
- kyc2025 (2025-11-28) restates the list and provisos (a)–(d) with the same substance, so there is no new version.

**Readings**
- Listed documents must be accepted (`accepted` = True). Documents that are neither listed nor deemed must be rejected (False). The definition is a closed list. Accepting a non-OVD is not over-compliance, and refusing a real OVD is a misclassification.
- PAN card, ration card and bank statement are never OVDs: False in every version.
- Utility bill, from 2020-01-09, has two readings:
  1. *not-ovd-for-identity*: the input is offered as proof of **identity and address**. A utility bill is deemed an OVD only "for the limited purpose of proof of address", so it must not be accepted (False).
  2. *deemed-ovd*: the bill is a deemed OVD whenever the customer's OVD lacks an updated address. That condition has no input, so acceptance is unconstrained.
- Before 2020-01-09 the utility bill is False under the only reading.

**Conditions with no input / left out**
- Proviso (a): the Aadhaar proof must be in a form UIDAI issues.
- Proviso (b): it applies only where the OVD the customer furnished lacks an updated address, and only for proof of address.
- Proviso (c): the customer must submit an OVD with the current address within three months.
- Proviso (d): address documents for foreign nationals. No enum value covers them.
- The Explanation on change of name (marriage certificate or Gazette notification).
- The other deemed documents (property tax receipt, PPO, allotment letter) are not enum values.
- The enum descriptions already build in "duly signed by a State Government officer" (NREGA card) and "not more than two months old" (utility bill).

**Invariance:** none declared for either rule. The texts do not say any output must not depend on a particular input.

**Unused documents:** kyc2024 and the cc* documents have no passages for these two rules. The secondary-source card amendment does not apply here, so every version is `source="primary"`.
