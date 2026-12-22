# Review: RBI (Commercial Banks - Know Your Customer) Directions, 2025

- Clauses: 419 checkable, 265 not checkable, 61 unsure.
- Rules: 15. The two encodings differ on 6.
- Until you choose, both encodings count: a program breaks a rule only if it breaks every reading of both.
- Until you approve a rule, it proves nothing.

## ovd-acceptance

**Not approved.**

> ‘Officially Valid Document (OVD)’ means the passport, the driving licence, proof of possession of Aadhaar number, the Voter's Identity Card that the Election Commission of India issues, the job card that NREGA issues and an officer of the State Government duly signs, and the letter that the National Population Register issues containing details of name and address.
> (para 5)

| Name | What it is |
| --- | --- |
| document_type | Type of document the customer submitted. |
| signed_by_state_officer | Whether an officer of the State Government has signed the document. |
| has_name_and_address | Whether the document contains details of name and address. |
| in_uidai_issued_form | Whether the document is in a form issued by the Unique Identification Authority of India. |
| name_changed_since_issue | Whether the customer's name has changed since the document was issued. |
| name_change_support | What was submitted with the document to show the change of name. |
| accepted_as_ovd (outcome) | Whether the program accepted the document as an officially valid document in general, leaving aside any acceptance limited to proof of address. |

**Cases** ("or" marks readings that differ)

| document_type | signed_by_state_officer | has_name_and_address | in_uidai_issued_form | name_changed_since_issue | name_change_support | The rule allows |
| --- | --- | --- | --- | --- | --- | --- |
| passport | False | True | False | False | none | accepted_as_ovd: must be True |
| pan_card | False | True | False | False | none | accepted_as_ovd: must be False |
| driving_licence | False | True | False | False | none | accepted_as_ovd: must be True |
| utility_bill | False | True | False | False | none | accepted_as_ovd: must be False |
| aadhaar_possession_proof | False | True | False | False | none | accepted_as_ovd: must be False or must be True |

**Not covered by this rule**

- A pension payment order counts as proof of address only if issued to a retired employee by a Government Department or Public Sector Undertaking and if it contains the address, and there is no input for its issuer.
- A utility bill counts as proof of address only if it is not more than two months old and comes from a listed kind of service provider, and there is no input for its age or provider.
- An employer's accommodation letter counts as proof of address only if issued by one of the listed kinds of employer, or as a leave and licence agreement with one, and there is no input for the employer.
- No input or output covers documents deemed OVDs for the limited purpose of proof of address, including that the OVD lacks an updated address, that a utility bill is not more than two months old, that a pension payment order contains the address, and who issued the pension order or accommodation letter.
- No input or output covers the customer's duty to submit an OVD with current address within three months of submitting a document deemed an OVD for proof of address.
- No input or output covers the documents of foreign governments and letters of foreign missions that are to be accepted as proof of address where a foreign national's OVD has no address.
- No input says whether the marriage certificate or Gazette notification indicates the customer's particular change of name.
- No input says whether the voter's identity card was issued by the Election Commission of India, the job card by NREGA or the letter by the National Population Register, as paragraph 5(1)(xiv) requires.
- The Voter's Identity Card must be issued by the Election Commission of India, the job card by NREGA and the letter by the National Population Register, and no input says who issued the document.
- The customer must submit an OVD with the current address within three months of submitting a deemed OVD, and there is no input for either date.
- The equivalent e-documents of the proof of address documents are also accepted, and no input says whether the document is an equivalent e-document.
- The marriage certificate or Gazette notification must indicate the change of name in question, and no input says whether it does.
- When an OVD lacks an updated address, certain other documents are deemed OVDs for the limited purpose of proof of address, and there is no input for the state of the OVD's address and no output for acceptance limited to proof of address.
- Where a foreign national's OVD has no address, documents issued by foreign Government departments and a letter from the Foreign Embassy or Mission in India must be accepted as proof of address, and there is no input for the customer's nationality or for these documents.

## beneficial-owner

**Not approved.**

> Where the customer is a company, the beneficial owner is the natural person(s), who, whether acting alone or together, or through one or more juridical persons, has / have a controlling ownership interest or who exercises control through other means. Explanation: For the purpose of this sub-clause- • ‘Controlling ownership interest’ means ownership of / entitlement to more than 10 percent of the shares or capital or profits of the company.
> (para 5)

> Where the customer is a partnership firm, the beneficial owner is the natural person(s), who, whether acting alone or together, or through one or more juridical person(s), has / have ownership of / entitlement to more than 10 percent of capital or profits of the partnership or who exercises control through other means. Explanation: For the purpose of this sub-clause, ‘control’ shall include the right to control the management or policy decision.
> (para 5)

> Where the customer is an unincorporated association or body of individuals, the beneficial owner is the natural person(s), who, whether acting alone or together, or through one or more juridical person, has / have ownership of / entitlement to more than 15 percent of the property or capital or profits of the unincorporated association or body of individuals. Explanation: Term ‘body of individuals’ includes societies.
> (para 5)

| Name | What it is |
| --- | --- |
| customer_type | Legal form of the customer. |
| is_natural_person | Whether the person being assessed is a natural person. |
| shares_pct | Share of the customer's shares the person owns or is entitled to, taking together what is held alone, together with others and through juridical persons. |
| capital_pct | Share of the customer's capital the person owns or is entitled to, taking together what is held alone, together with others and through juridical persons. |
| profits_pct | Share of the customer's profits the person owns or is entitled to, taking together what is held alone, together with others and through juridical persons. |
| property_pct | Share of the customer's property the person owns or is entitled to, taking together what is held alone, together with others and through juridical persons. |
| can_appoint_majority_directors | Whether the person has the right to appoint the majority of the customer's directors. |
| can_control_management_or_policy | Whether the person has the right to control the customer's management or policy decisions, by any means. |
| has_other_control | Whether the person exercises control over the customer through means not covered by the other inputs. |
| is_senior_managing_official | Whether the person holds the position of senior managing official of the customer. |
| owner_otherwise_identified | Whether any natural person has been identified as beneficial owner of the customer on the basis of ownership or control. |
| is_beneficial_owner (outcome) | Whether the program treated the person as a beneficial owner of the customer. |

**Cases** ("or" marks readings that differ)

| customer_type | is_natural_person | shares_pct | capital_pct | profits_pct | property_pct | can_appoint_majority_directors | can_control_management_or_policy | has_other_control | is_senior_managing_official | owner_otherwise_identified | The rule allows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| company | True | 0 | 0 | 0 | 0 | False | False | False | False | True | is_beneficial_owner: must be False |
| company | True | 9.99 | 0 | 0 | 0 | False | False | False | False | True | is_beneficial_owner: must be False |
| company | True | 10.01 | 0 | 0 | 0 | False | False | False | False | True | is_beneficial_owner: must be True |
| company | True | 14.99 | 0 | 0 | 0 | False | False | False | False | True | is_beneficial_owner: must be True |

**The two encodings differ**

- Whether an input can happen: A True, B False.
  - customer_type=partnership_firm, is_natural_person=True, shares_pct=9.99, capital_pct=0, profits_pct=0, property_pct=0, can_appoint_majority_directors=False, can_control_management_or_policy=False, has_other_control=False, is_senior_managing_official=False, owner_otherwise_identified=True
  - customer_type=partnership_firm, is_natural_person=True, shares_pct=10, capital_pct=0, profits_pct=0, property_pct=0, can_appoint_majority_directors=False, can_control_management_or_policy=False, has_other_control=False, is_senior_managing_official=False, owner_otherwise_identified=True
  - customer_type=partnership_firm, is_natural_person=True, shares_pct=10.01, capital_pct=0, profits_pct=0, property_pct=0, can_appoint_majority_directors=False, can_control_management_or_policy=False, has_other_control=False, is_senior_managing_official=False, owner_otherwise_identified=True

**Not covered by this rule**

- No customer type or input covers trusts, whose author, trustee, beneficiaries with 10 percent or more interest and other ultimate controllers are to be identified under paragraph 5(1)(iv)(d).
- No input says whether the senior managing official is the 'relevant' natural person where the customer has more than one.
- The fallback applies to the 'relevant' natural person holding the position of senior managing official, and no input says which of several such officials is the relevant one.
- Where the customer is a trust, the author, the trustee, beneficiaries with 10 percent or more interest and any other natural person with ultimate effective control must be identified, and trust is not among the customer types.

## otp-ekyc-credit

**Not approved.**

> The aggregate balance of all the deposit accounts of the customer shall not exceed Rupees One Lakh.
> (para 25)

> The aggregate of all credits in a financial year, in all the deposit accounts taken together, shall not exceed Rupees Two Lakh.
> (para 25)

| Name | What it is |
| --- | --- |
| opened_with_otp_ekyc | Whether the account was opened using Aadhaar OTP based e-KYC. |
| opened_non_face_to_face | Whether the account was opened in non-face-to-face mode. |
| later_identification | How the customer was identified after the account was opened, if that was completed before the credit. |
| aggregate_balance_before | Total balance of all the customer's deposit accounts just before the credit. |
| year_credits_before | Total credits to all the customer's deposit accounts in the financial year of the credit, before it. |
| credit_amount | Amount of the credit to the deposit account. |
| credit_allowed (outcome) | Whether the program allowed the credit, as regards the customer's total balance and total credits. |

**Cases** ("or" marks readings that differ)

| opened_with_otp_ekyc | opened_non_face_to_face | later_identification | aggregate_balance_before | year_credits_before | credit_amount | The rule allows |
| --- | --- | --- | --- | --- | --- | --- |
| True | True | none | 90000 | 90000 | 9999.99 | credit_allowed: anything |
| True | True | repeat_otp_ekyc | 90000 | 90000 | 9999.99 | credit_allowed: anything |
| True | True | none | 90000 | 90000 | 10000.01 | credit_allowed: must be False |
| True | True | repeat_otp_ekyc | 90000 | 90000 | 10000.01 | credit_allowed: must be False |
| True | True | paragraph_23 | 90000 | 90000 | 10000.01 | credit_allowed: anything or must be False |
| True | True | v_cip | 90000 | 90000 | 10000.01 | credit_allowed: anything or must be False |

**The two encodings differ**

- Whether an outcome breaks one of the readings: breaks some reading: A False, B True.
  - opened_with_otp_ekyc=True, opened_non_face_to_face=True, later_identification=paragraph_23, aggregate_balance_before=90000, year_credits_before=90000, credit_amount=10000.01 -> credit_allowed=True
  - opened_with_otp_ekyc=True, opened_non_face_to_face=True, later_identification=v_cip, aggregate_balance_before=90000, year_credits_before=90000, credit_amount=10000.01 -> credit_allowed=True
  - opened_with_otp_ekyc=True, opened_non_face_to_face=True, later_identification=paragraph_23, aggregate_balance_before=100000, year_credits_before=100000, credit_amount=0.01 -> credit_allowed=True

**Not covered by this rule**

- No input says whether a repeat OTP e-KYC was an updation or periodic updation of KYC, to which paragraph 42(3)(vi) says the conditions of paragraph 25 do not apply.
- The bank must cease the account's operation when the aggregate balance exceeds one lakh rupees, and this rule has no output for that.
- The bank must have monitoring systems that generate alerts on any violation of the conditions, and there is no output for an alert.
- The bank must obtain a declaration that no other account has been or will be opened using OTP based KYC in non-face-to-face mode with another regulated entity, and there is no input for it.
- The customer must give specific consent for authentication through OTP, and there is no input for it.
- Transaction alerts and OTPs must go only to the mobile number registered with Aadhaar, and there is no input or output for it.

## otp-ekyc-operation

**Not approved.**

> In case the balance exceeds the threshold, the bank shall cease the account’s operation, until it completes the CDD as mentioned at (6) below.
> (para 25)

> The bank shall not allow accounts, both deposit and borrowal, opened using OTP based e-KYC to operate for more than one year unless it carries out identification as per paragraph 23 or as per paragraphs 26 and 27 (V-CIP).
> (para 25)

| Name | What it is |
| --- | --- |
| opened_with_otp_ekyc | Whether the account was opened using Aadhaar OTP based e-KYC. |
| opened_non_face_to_face | Whether the account was opened in non-face-to-face mode. |
| account_type | Type of the account. |
| opening_date | Day the account was opened. |
| as_of_date | Day for which the program decides whether the account operates. |
| aggregate_balance | Total balance of all the customer's deposit accounts on the as-of date. |
| later_identification | How the customer was identified after the account was opened, if that was completed by the as-of date. |
| operation_allowed (outcome) | Whether the program let the account operate on the as-of date. |

**Cases** ("or" marks readings that differ)

| opened_with_otp_ekyc | opened_non_face_to_face | account_type | opening_date | as_of_date | aggregate_balance | later_identification | The rule allows |
| --- | --- | --- | --- | --- | --- | --- | --- |
| True | True | deposit | 2026-01-15 | 2026-06-15 | 99999.99 | none | operation_allowed: anything |
| True | True | deposit | 2026-01-15 | 2026-06-15 | 99999.99 | repeat_otp_ekyc | operation_allowed: anything |
| True | True | deposit | 2026-01-15 | 2026-06-15 | 100000.01 | none | operation_allowed: must be False |
| True | True | deposit | 2026-01-15 | 2026-06-15 | 100000.01 | repeat_otp_ekyc | operation_allowed: must be False |
| True | True | deposit | 2026-01-15 | 2027-01-15 | 50000 | none | operation_allowed: anything or must be False |
| True | True | deposit | 2026-01-15 | 2027-01-15 | 50000 | repeat_otp_ekyc | operation_allowed: anything or must be False |

**Not covered by this rule**

- Borrowal accounts must have no further debits if the CDD is not completed within a year, and there is no input for the kind of transaction and no output for debits.
- Deposit accounts must be closed immediately if the CDD is not completed within a year, and there is no output for closure.
- If Aadhaar details are used in the V-CIP, the entire process including a fresh Aadhaar OTP authentication must be followed, and this rule has no input for how the V-CIP was done.
- No input or output distinguishes debits from other operations, although after a year without the CDD a borrowal account is to be allowed no further debits.
- No input says whether a repeat OTP e-KYC was an updation or periodic updation of KYC, to which paragraph 42(3)(vi) says the conditions of paragraph 25 do not apply.
- No input says whether the total balance exceeded Rupees One Lakh on an earlier day and has since fallen, although operation is to cease until the CDD is completed.
- No output covers the duty to close a deposit account immediately if the CDD is not completed within a year.
- Only term loans may be sanctioned in borrowal accounts, up to an aggregate of 60,000 rupees in a year, and there is no input for the type or amount of loans.
- The identification must be completed within the year, and there is no input for the day it was completed.

## otp-ekyc-vcip-conversion

**Not approved.**

> If the bank uses Aadhaar details under paragraphs 26 and 27, it shall follow the process in its entirety, including fresh Aadhaar OTP authentication.
> (para 25)

| Name | What it is |
| --- | --- |
| aadhaar_details_used | Whether Aadhaar details were used in the V-CIP of a customer whose account was opened using OTP based e-KYC. |
| new_otp_authentication_done | Whether a new Aadhaar OTP authentication was carried out for this V-CIP, separate from the one at account opening. |
| other_vcip_steps_completed | Whether all steps of the V-CIP process other than Aadhaar OTP authentication were carried out. |
| identification_accepted (outcome) | Whether the program accepted the V-CIP as completed identification of the customer. |

**Cases** ("or" marks readings that differ)

| aadhaar_details_used | new_otp_authentication_done | other_vcip_steps_completed | The rule allows |
| --- | --- | --- | --- |
| True | True | True | identification_accepted: anything |
| True | True | False | identification_accepted: must be False |
| True | False | True | identification_accepted: must be False |
| False | True | True | identification_accepted: anything |
| False | True | False | identification_accepted: anything or must be False |
| False | False | False | identification_accepted: anything or must be False |

**Not covered by this rule**

- No input says how the Aadhaar details were obtained in the V-CIP, by OTP based e-KYC authentication or by offline verification, which paragraph 27(2)(vi) treats as separate options.
- The individual standards of paragraph 27 for V-CIP infrastructure, procedure and records are covered only by a single input for all other steps, so no input says which step was missed.
- The video process must be undertaken within three working days of obtaining the identification information, and an Aadhaar XML file or QR code must be no older than three working days, and there is no input for these dates.

## small-account-credit

**Not approved.**

> the bank shall open a ‘Small Account’, which entails the following limitations: (1) the aggregate of all credits in a financial year does not exceed Rupees One Lakh;
> (para 28)

| Name | What it is |
| --- | --- |
| is_small_account | Whether the account is a small account. |
| year_credits_before | Total credits to the account in the financial year of the credit, before it. |
| credit_amount | Amount of the credit. |
| credit_allowed (outcome) | Whether the program allowed the credit, as regards the account's total credits in the financial year. |

**Cases** ("or" marks readings that differ)

| is_small_account | year_credits_before | credit_amount | The rule allows |
| --- | --- | --- | --- |
| True | 90000 | 9999.99 | credit_allowed: anything |
| False | 90000 | 9999.99 | credit_allowed: anything |
| True | 90000 | 10000.01 | credit_allowed: must be False |
| True | 0 | 100000.01 | credit_allowed: must be False |

**Not covered by this rule**

- An account made ineligible as a small account by exceeding the limits may still be allowed withdrawals within the small account limits, and there is no output for withdrawals.
- Foreign remittances must not be credited unless the customer's identity is fully established, and there is no input for the source of the credit or the customer's identification.
- No input says whether the credit is a foreign remittance, which paragraph 28(4)(ix) bars until the customer's identity is fully established.
- No output covers the bank's duty to open a small account for an individual who desires to open a bank account.
- The aggregate of withdrawals and transfers in a month must not exceed 10,000 rupees, and there is no input or output for it.
- The balance must not exceed 50,000 rupees at any time, except for deposits through Government grants, welfare benefits and payment against procurements, and there is no input for the balance or the source of the credit.

## small-account-operation

**Not approved.**

> The account shall remain operational initially for a period of 12 months which the bank can extend for a further period of 12 months, provided the account holder applies and furnishes evidence of having applied for any of the OVDs during the first 12 months of the opening of the said account.
> (para 28)

| Name | What it is |
| --- | --- |
| is_small_account | Whether the account is a small account on the as-of date. |
| opening_date | Day the account was opened. |
| as_of_date | Day for which the program decides whether the account is operational. |
| extension_applied | Whether the account holder applied for an extension of the account's period of operation. |
| extension_granted | Whether the bank extended the account's period of operation. |
| ovd_application_date | Day the account holder applied for an officially valid document; absent if they did not. |
| ovd_evidence_date | Day the account holder furnished evidence of the application for an officially valid document; absent if they did not. |
| in_notified_period | Whether the as-of date falls in a period notified by the Central Government for the operation of small accounts. |
| holder_is_prisoner | Whether the account holder is a prisoner in a jail. |
| jail_address_proof_date | Day the account holder last submitted proof of address issued by the officer in-charge of the jail; absent if never. |
| account_operational (outcome) | Whether the program treated the account as operational on the as-of date. |

**Cases** ("or" marks readings that differ)

| is_small_account | opening_date | as_of_date | extension_applied | extension_granted | ovd_application_date | ovd_evidence_date | in_notified_period | holder_is_prisoner | jail_address_proof_date | The rule allows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| True | 2026-01-15 | 2026-01-15 | False | False | None | None | False | False | None | account_operational: must be True |
| True | 2026-01-15 | 2026-06-01 | False | False | None | None | False | False | None | account_operational: must be True |
| False | 2026-01-15 | 2027-01-14 | False | False | None | None | False | False | None | account_operational: anything |
| True | 2026-01-15 | 2027-01-15 | False | False | None | None | False | False | None | account_operational: must be False or must be True |
| False | 2026-01-15 | 2027-01-15 | False | False | None | None | False | False | None | account_operational: anything |
| True | 2026-01-15 | 2027-01-16 | False | False | None | None | False | False | None | account_operational: must be False |
| True | 2026-01-15 | 2028-01-14 | False | False | None | None | False | False | None | account_operational: must be False |
| True | 2026-01-15 | 2028-01-15 | True | True | 2026-10-01 | 2026-11-01 | False | False | None | account_operational: must be False or must be True |
| True | 2026-01-15 | 2026-06-01 | False | False | None | None | True | True | None | account_operational: anything or must be False or must be True |
| True | 2026-01-15 | 2027-01-14 | True | True | 2026-10-01 | 2026-11-01 | True | True | None | account_operational: anything or must be False or must be True |

**The two encodings differ**

- Whether an input can happen: A True, B False.
  - is_small_account=True, opening_date=2026-01-15, as_of_date=2027-06-01, extension_applied=True, extension_granted=True, ovd_application_date=2026-10-01, ovd_evidence_date=2027-06-02, in_notified_period=False, holder_is_prisoner=False, jail_address_proof_date=None
- Whether an outcome breaks one of the readings: breaks some reading: A True, B False.
  - is_small_account=True, opening_date=2026-01-15, as_of_date=2026-06-01, extension_applied=False, extension_granted=False, ovd_application_date=None, ovd_evidence_date=None, in_notified_period=True, holder_is_prisoner=True, jail_address_proof_date=None -> account_operational=True
  - is_small_account=True, opening_date=2026-01-15, as_of_date=2027-01-14, extension_applied=True, extension_granted=True, ovd_application_date=2026-10-01, ovd_evidence_date=2026-11-01, in_notified_period=True, holder_is_prisoner=True, jail_address_proof_date=None -> account_operational=True
  - is_small_account=True, opening_date=2026-01-15, as_of_date=2027-01-15, extension_applied=True, extension_granted=True, ovd_application_date=2026-10-01, ovd_evidence_date=2026-11-01, in_notified_period=True, holder_is_prisoner=True, jail_address_proof_date=None -> account_operational=True

**Not covered by this rule**

- No input gives the day the account holder applied for the extension, although the first 12 months may be read as the time limit for that application too.
- No input gives the earlier days on which a prisoner submitted the jail's proof of address, although it is to be submitted annually.
- No input says whether the account has breached the limits on credits, withdrawals or balance, or raises suspicion or another high-risk scenario requiring identification under paragraph 28(4)(viii).
- No input says whether the document applied for is one of the OVDs that paragraph 5(1)(xiv) lists.
- On suspicion of money laundering or terrorist financing or in other high-risk scenarios the bank must establish the customer's identity under paragraph 23 or by V-CIP, and there is no input for the suspicion or the identification.
- The account 'shall remain operational' in a notified period, and there is no input for when that period began, which would show whether the account was still operational then.
- The application for the extension may itself have to be made during the first 12 months, and there is no input for the day it was made.
- The bank must review the entire relaxation provisions after 24 months, and there is no input or output for the review.
- The document applied for must be one of the OVDs, and no input says which document was applied for.
- The extension is for a further period of 12 months, and there is no input for the period the bank actually granted.

## kyc-updation-due

**Not approved.**

> the bank shall carry out periodic updation at least once in every two years for high-risk customers, once in every eight years for medium risk customers and once in every 10 years for low-risk customers from the date of opening of the account / last KYC updation.
> (para 42)

| Name | What it is |
| --- | --- |
| risk_category | Risk category of the customer. |
| opening_date | Day the account was opened. |
| last_updation_date | Day of the last KYC updation; absent if there has been none. |
| updation_due_date (outcome) | Day the program set as the due date of the next periodic updation of KYC. |

**Cases** ("or" marks readings that differ)

| risk_category | opening_date | last_updation_date | The rule allows |
| --- | --- | --- | --- |
| low | 2025-12-01 | None | updation_due_date: at most 2035-11-30 or at most 2035-12-01 |
| low | 2016-01-15 | None | updation_due_date: at most 2026-01-14 or at most 2026-01-15 |
| low | 2016-01-15 | 2016-01-15 | updation_due_date: at most 2026-01-14 or at most 2026-01-15 |
| low | 2016-01-15 | 2024-03-31 | updation_due_date: at most 2034-03-30 or at most 2034-03-31 |
| low | 2016-01-15 | 2025-12-01 | updation_due_date: at most 2035-11-30 or at most 2035-12-01 |
| low | 2024-02-29 | None | updation_due_date: at most 2034-02-28 or at most 2034-03-01 |
| low | 2016-01-15 | 2024-02-29 | updation_due_date: at most 2034-02-28 or at most 2034-03-01 |
| low | 2023-02-28 | None | updation_due_date: at most 2033-02-27 or at most 2033-02-28 |
| low | 2023-03-01 | None | updation_due_date: at most 2033-02-28 or at most 2033-03-01 |
| low | 2023-12-31 | None | updation_due_date: at most 2033-12-30 or at most 2033-12-31 |

**Not covered by this rule**

- No input gives the periodicity in the bank's own approved KYC policy, which may be more frequent than the minimum.
- The bank must follow a risk-based approach under a documented Board-approved policy, which may set a more frequent updation than the minimum, and there is no input for the bank's own periodicity.

## kyc-overdue-treatment

**Not approved.**

> in respect of an individual customer who is categorised as low-risk, the bank shall allow all transactions and ensure the updation of KYC within one year of its falling due for KYC or up to June 30, 2026, whichever is later.
> (para 42)

> This shall also apply to low-risk individual customers for whom periodic updation of KYC has already fallen due.
> (para 42)

| Name | What it is |
| --- | --- |
| is_individual | Whether the customer is an individual. |
| risk_category | Risk category of the customer. |
| updation_due_date | Day the customer's KYC falls or fell due for periodic updation. |
| transaction_date | Day of the transaction the customer asks for. |
| kyc_updated | Whether the KYC updation that fell due had been completed by the transaction date. |
| updation_deadline (outcome) | Last day the program gave for completing the KYC updation that fell due. |
| transaction_allowed (outcome) | Whether the program allowed the transaction, as regards the state of the customer's KYC updation. |

**Cases** ("or" marks readings that differ)

| is_individual | risk_category | updation_due_date | transaction_date | kyc_updated | The rule allows |
| --- | --- | --- | --- | --- | --- |
| True | low | 2019-05-01 | 2025-12-01 | False | updation_deadline: at most 2026-06-30 or must be 2026-06-30; transaction_allowed: must be True |
| True | low | 2019-05-01 | 2025-12-01 | True | updation_deadline: at most 2026-06-30 or must be 2026-06-30; transaction_allowed: must be True |
| True | low | 2019-05-01 | 2026-07-01 | False | updation_deadline: at most 2026-06-30 or must be 2026-06-30; transaction_allowed: anything or must be True |
| True | low | 2019-05-01 | 2026-07-01 | True | updation_deadline: at most 2026-06-30 or must be 2026-06-30; transaction_allowed: anything or must be True |
| True | low | 2025-07-01 | 2026-06-30 | False | updation_deadline: at most 2026-06-30 or at most 2026-07-01 or must be 2026-06-30 or must be 2026-07-01; transaction_allowed: must be True |
| True | low | 2025-07-01 | 2026-06-30 | True | updation_deadline: at most 2026-06-30 or at most 2026-07-01 or must be 2026-06-30 or must be 2026-07-01; transaction_allowed: must be True |
| True | low | 2025-07-01 | 2026-07-01 | False | updation_deadline: at most 2026-06-30 or at most 2026-07-01 or must be 2026-06-30 or must be 2026-07-01; transaction_allowed: anything or must be True |
| True | low | 2025-07-01 | 2026-07-01 | True | updation_deadline: at most 2026-06-30 or at most 2026-07-01 or must be 2026-06-30 or must be 2026-07-01; transaction_allowed: anything or must be True |
| True | low | 2025-07-02 | 2026-07-01 | False | updation_deadline: at most 2026-07-01 or at most 2026-07-02 or must be 2026-07-01 or must be 2026-07-02; transaction_allowed: must be True |
| True | low | 2025-07-02 | 2026-07-01 | True | updation_deadline: at most 2026-07-01 or at most 2026-07-02 or must be 2026-07-01 or must be 2026-07-02; transaction_allowed: must be True |

**The two encodings differ**

- Whether an outcome is a proven break: breaks every reading: A False, B True.
  - is_individual=True, risk_category=low, updation_due_date=2019-05-01, transaction_date=2026-07-01, kyc_updated=True -> updation_deadline=2019-04-30, transaction_allowed=False
  - is_individual=True, risk_category=low, updation_due_date=2019-05-01, transaction_date=2026-07-01, kyc_updated=True -> updation_deadline=2019-05-01, transaction_allowed=False
  - is_individual=True, risk_category=low, updation_due_date=2019-05-01, transaction_date=2026-07-01, kyc_updated=True -> updation_deadline=2019-05-02, transaction_allowed=False
- Whether an outcome breaks one of the readings: breaks some reading: A True, B False.
  - is_individual=True, risk_category=medium, updation_due_date=2026-03-10, transaction_date=2026-03-10, kyc_updated=False -> updation_deadline=2026-03-11, transaction_allowed=False
  - is_individual=True, risk_category=medium, updation_due_date=2026-03-10, transaction_date=2026-03-10, kyc_updated=False -> updation_deadline=2026-03-11, transaction_allowed=True
  - is_individual=True, risk_category=medium, updation_due_date=2026-03-10, transaction_date=2026-03-11, kyc_updated=False -> updation_deadline=2026-03-11, transaction_allowed=False

**Not covered by this rule**

- No input or output covers the advance intimations before the due date and the reminders after it that paragraph 42(7) requires.
- No input or output covers the duty to subject the accounts of these low-risk individual customers to regular monitoring.
- The bank must give at least three advance intimations before the due date and at least three reminders after it, including one by letter each time, and there is no input or output for them.
- The bank must subject the accounts of these low-risk individual customers to regular monitoring, and there is no input or output for it.

## sanctions-list-account

**Not approved.**

> The bank shall ensure that in terms of section 51A of the Unlawful Activities (Prevention) (UAPA) Act, 1967 and amendments thereto, it does not have any account in the name of individuals / entities appearing in the lists of individuals and entities, suspected of having terrorist links, which are approved by and periodically circulated by the United Nations Security Council (UNSC).
> (para 56)

| Name | What it is |
| --- | --- |
| on_isil_al_qaida_list | Whether the individual or entity appears in the current ISIL (Da'esh) and Al-Qaida Sanctions List. |
| on_taliban_list | Whether the individual or entity appears in the current Taliban Sanctions List. |
| on_2007_order_schedules | Whether the individual or entity appears in the current lists in the Schedules to the Prevention and Suppression of Terrorism (Implementation of Security Council Resolutions) Order, 2007. |
| account_allowed (outcome) | Whether the program opened or kept an account in the name of the individual or entity, as regards these lists. |

**Cases** ("or" marks readings that differ)

| on_isil_al_qaida_list | on_taliban_list | on_2007_order_schedules | The rule allows |
| --- | --- | --- | --- |
| True | True | True | account_allowed: must be False |
| True | True | False | account_allowed: must be False |
| False | False | True | account_allowed: anything or must be False |
| False | False | False | account_allowed: anything |

**Not covered by this rule**

- No input covers any list of individuals and entities approved and circulated by the UNSC other than the two named in paragraph 56(1).
- No input or output covers accounts whose holders only resemble a listed individual or entity, which are to be reported to FIU-IND and advised to the Ministry of Home Affairs.
- No input or output covers verifying the lists daily and taking account of additions, deletions and other changes to them.
- No output covers the freezing of assets under section 51A of the UAPA by the procedure in the Order dated February 2, 2021.
- The bank must follow the asset freezing procedure of the UAPA Order dated February 2, 2021, and there is no output for freezing.
- The bank must report accounts resembling a listed individual or entity to FIU-IND and advise the Ministry of Home Affairs, and there is no input for a resemblance and no output for a report.
- The bank must verify the lists daily and take every change into account, and there is no input for when the lists were last checked.

## ckycr-upload

**Not approved.**

> the bank shall capture customer’s KYC records and upload onto CKYCR within 10 days of commencement of an account-based relationship with the customer.
> (para 65)

> the bank shall upload / update the KYC data pertaining to accounts of individual customers and LEs opened prior to the above-mentioned dates as per clauses (5) and (6), respectively, at the time of periodic updation as specified in paragraph 42 of these Directions, or earlier, when the updated KYC information is obtained / received from the customer.
> (para 65)

| Name | What it is |
| --- | --- |
| customer_type | Whether the customer is an individual or a legal entity. |
| is_scheduled_commercial_bank | Whether the bank is a Scheduled Commercial Bank. |
| relationship_start_date | Day the account-based relationship with the customer commenced. |
| opening_date | Day the account was opened. |
| periodic_updation_date | Day the periodic updation of the customer's KYC took place; absent if it has not. |
| updated_info_received_date | Day updated KYC information was first obtained or received from the customer; absent if none was. |
| upload_date (outcome) | Day the program uploaded the customer's KYC data for the account to the Central KYC Records Registry; absent if it did not. |

**Cases** ("or" marks readings that differ)

| customer_type | is_scheduled_commercial_bank | relationship_start_date | opening_date | periodic_updation_date | updated_info_received_date | The rule allows |
| --- | --- | --- | --- | --- | --- | --- |
| individual | True | 2016-12-31 | 2016-12-31 | 2026-06-15 | 2026-06-15 | upload_date: at most 2026-06-15 or at most 2026-06-22 |
| individual | True | 2016-12-31 | 2016-12-31 | 2026-03-16 | 2026-06-15 | upload_date: at most 2026-03-16 or at most 2026-03-23 |
| individual | True | 2016-12-31 | 2016-12-31 | 2026-06-15 | 2026-01-12 | upload_date: at most 2026-01-12 or at most 2026-01-19 |
| individual | True | 2016-12-31 | 2016-12-31 | 2026-03-16 | 2026-01-12 | upload_date: at most 2026-01-12 or at most 2026-01-19 |
| individual | True | 2017-01-01 | 2017-01-01 | 2026-06-15 | 2026-06-15 | upload_date: at most 2017-02-01 |
| individual | True | 2017-01-01 | 2017-01-01 | 2026-03-16 | 2026-06-15 | upload_date: at most 2017-02-01 |
| individual | True | 2017-03-31 | 2017-03-31 | 2026-06-15 | 2026-06-15 | upload_date: at most 2017-04-09 or at most 2017-04-10 |
| individual | True | 2017-03-31 | 2017-03-31 | 2026-03-16 | 2026-06-15 | upload_date: at most 2017-04-09 or at most 2017-04-10 |
| individual | True | 2017-04-01 | 2017-04-01 | 2026-06-15 | 2026-06-15 | upload_date: at most 2017-04-10 or at most 2017-04-11 |
| individual | True | 2017-04-01 | 2017-04-01 | 2026-03-16 | 2026-06-15 | upload_date: at most 2017-04-10 or at most 2017-04-11 |

**The two encodings differ**

- Whether an outcome is a proven break: breaks every reading: A False, B True.
  - customer_type=individual, is_scheduled_commercial_bank=True, relationship_start_date=2025-12-01, opening_date=2025-12-12, periodic_updation_date=2026-06-15, updated_info_received_date=2026-06-15 -> upload_date=2025-12-23
  - customer_type=individual, is_scheduled_commercial_bank=True, relationship_start_date=2025-12-01, opening_date=2025-12-12, periodic_updation_date=2026-06-15, updated_info_received_date=2026-06-15 -> upload_date=2026-06-14
  - customer_type=individual, is_scheduled_commercial_bank=True, relationship_start_date=2025-12-01, opening_date=2025-12-12, periodic_updation_date=2026-06-15, updated_info_received_date=2026-06-15 -> upload_date=2026-06-15
- Whether an outcome breaks one of the readings: breaks some reading: A True, B False.
  - customer_type=individual, is_scheduled_commercial_bank=True, relationship_start_date=2015-06-10, opening_date=2015-06-10, periodic_updation_date=2016-12-31, updated_info_received_date=2026-06-15 -> upload_date=2017-01-01
  - customer_type=individual, is_scheduled_commercial_bank=True, relationship_start_date=2015-06-10, opening_date=2015-06-10, periodic_updation_date=2016-12-31, updated_info_received_date=2026-06-15 -> upload_date=2017-01-06
  - customer_type=individual, is_scheduled_commercial_bank=True, relationship_start_date=2015-06-10, opening_date=2015-06-10, periodic_updation_date=2016-12-31, updated_info_received_date=2026-06-15 -> upload_date=2017-01-07

**Not covered by this rule**

- Paragraph 65(2) also requires the bank to capture the customer's KYC records, and the interface has no output for whether or when they were captured.
- Paragraph 65(2) requires the bank to capture the customer's KYC records as well as upload them, and there is no output for whether or when they were captured.
- Paragraph 65(8) requires the bank to upload or update the KYC data of older accounts, and the interface has no input for whether the data is already in the registry, nor an output for an update as distinct from an upload.
- Paragraph 65(8) requires the bank to upload or update the KYC data of older accounts, and there is no input for whether the registry already holds a record or output for which of the two was done.

## ckycr-furnish-update

**Not approved.**

> whenever the bank obtains additional or updated information from any customer as per clause (10) below in this paragraph or Rule 9 (1C) of the PML Rules, the bank shall within seven days or within such period as may be notified by the Central Government, furnish the updated information to CKYCR, which shall update the KYC records of the existing customer in CKYCR.
> (para 65)

| Name | What it is |
| --- | --- |
| info_is_additional_or_updated | Whether the information obtained from the customer is additional to, or updates, what was held before. |
| obtained_under | Provision under which the information was obtained from the customer. |
| info_obtained_date | Day the bank obtained the information from the customer. |
| notified_period_days | Number of days in the period notified by the Central Government for furnishing the information; absent if none is notified. |
| info_furnished_date (outcome) | Day the program furnished the information to the Central KYC Records Registry; absent if it did not. |

**Cases** ("or" marks readings that differ)

| info_is_additional_or_updated | obtained_under | info_obtained_date | notified_period_days | The rule allows |
| --- | --- | --- | --- | --- |
| True | paragraph_65_clause_10 | 2025-12-01 | 1 | info_furnished_date: at most 2025-12-01 or at most 2025-12-02 or at most 2025-12-07 or at most 2025-12-08 |
| True | paragraph_65_clause_10 | 2025-12-01 | 3 | info_furnished_date: at most 2025-12-03 or at most 2025-12-04 or at most 2025-12-07 or at most 2025-12-08 |
| True | paragraph_65_clause_10 | 2025-12-01 | 6 | info_furnished_date: at most 2025-12-06 or at most 2025-12-07 or at most 2025-12-08 |
| True | paragraph_65_clause_10 | 2025-12-01 | 7 | info_furnished_date: at most 2025-12-07 or at most 2025-12-08 |
| True | paragraph_65_clause_10 | 2025-12-01 | 8 | info_furnished_date: at most 2025-12-08 or at most 2025-12-09 |
| True | paragraph_65_clause_10 | 2025-12-01 | 10 | info_furnished_date: at most 2025-12-10 or at most 2025-12-11 |
| True | paragraph_65_clause_10 | 2025-12-01 | 30 | info_furnished_date: at most 2025-12-30 or at most 2025-12-31 |
| True | paragraph_65_clause_10 | 2025-12-28 | 1 | info_furnished_date: at most 2025-12-28 or at most 2025-12-29 or at most 2026-01-03 or at most 2026-01-04 |
| True | paragraph_65_clause_10 | 2025-12-28 | 3 | info_furnished_date: at most 2025-12-30 or at most 2025-12-31 or at most 2026-01-03 or at most 2026-01-04 |
| True | paragraph_65_clause_10 | 2025-12-28 | 6 | info_furnished_date: at most 2026-01-02 or at most 2026-01-03 or at most 2026-01-04 |

**Not covered by this rule**

- The registry must update the existing customer's KYC record with the information furnished, and the interface has no output for that update.
- The registry must update the existing customer's KYC record with the information furnished, and there is no output for whether it did.
- The registry's update concerns an existing customer in CKYCR, and the interface has no input for whether the customer already has a record there.

## ckycr-update-notice

**Not approved.**

> CKYCR shall thereafter inform electronically all the reporting entities who have dealt with the concerned customer regarding updation of KYC record of the said customer.
> (para 65)

| Name | What it is |
| --- | --- |
| ckycr_record_updated | Whether the customer's KYC record in the Central KYC Records Registry has been updated. |
| is_reporting_entity | Whether the entity considered for a notice is a reporting entity. |
| entity_dealt_with_customer | Whether the entity considered for a notice has dealt with the customer. |
| notice_mode (outcome) | How the registry's program informed the entity of the updation of the customer's KYC record, if at all. |

**Cases** ("or" marks readings that differ)

| ckycr_record_updated | is_reporting_entity | entity_dealt_with_customer | The rule allows |
| --- | --- | --- | --- |
| True | True | True | notice_mode: must be electronic |
| True | True | False | notice_mode: anything |
| True | False | True | notice_mode: anything |

**Not covered by this rule**

- The registry must inform the entities after the record is updated ("thereafter"), and there is no date of the update or of the notice to check that order.
- The registry must inform the entities thereafter, that is after the record is updated, and the interface has no dates for the update or the notice.

## ckycr-update-retrieval

**Not approved.**

> Once CKYCR informs the bank regarding an update in the KYC record of an existing customer, the bank shall retrieve the updated KYC records from CKYCR and update the KYC record maintained by the bank.
> (para 65)

| Name | What it is |
| --- | --- |
| is_existing_customer | Whether the person the record concerns is an existing customer of the bank. |
| ckycr_update_informed | Whether the Central KYC Records Registry has informed the bank of an update in the person's KYC record. |
| record_retrieved (outcome) | Whether the program retrieved the person's updated KYC record from the registry. |
| bank_record_updated (outcome) | Whether the program updated the KYC record maintained by the bank from the registry's record. |

**Cases** ("or" marks readings that differ)

| is_existing_customer | ckycr_update_informed | The rule allows |
| --- | --- | --- |
| True | True | record_retrieved: must be True; bank_record_updated: must be True |
| True | False | record_retrieved: anything; bank_record_updated: anything |
| False | True | record_retrieved: anything; bank_record_updated: anything |

**Not covered by this rule**

- The bank must retrieve the record and update its own once the registry informs it, and the interface has no dates for the registry's information, the retrieval or the update.

## instrument-payment

**Not approved.**

> The bank shall not make payment of cheques / drafts / pay orders/ banker’s cheques, if the customer presents them beyond the period of three months from the date of such instruments.
> (para 67)

| Name | What it is |
| --- | --- |
| instrument_type | Type of the instrument presented to the bank. |
| instrument_date | Date of the instrument. |
| presentation_date | Day the customer presented the instrument to the bank. |
| payment_made (outcome) | Whether the bank made payment of the instrument. |

**Cases** ("or" marks readings that differ)

| instrument_type | instrument_date | presentation_date | The rule allows |
| --- | --- | --- | --- |
| bankers_cheque | 2025-12-15 | 2025-12-15 | payment_made: anything |
| bankers_cheque | 2025-12-15 | 2026-03-13 | payment_made: anything |
| bankers_cheque | 2025-12-15 | 2026-03-15 | payment_made: anything or must be False |
| bankers_cheque | 2025-12-15 | 2026-03-16 | payment_made: must be False |
| bankers_cheque | 2025-12-15 | 2026-03-17 | payment_made: must be False |
| cheque | 2025-12-15 | 2026-03-15 | payment_made: anything or must be False |

**The two encodings differ**

- Whether an outcome breaks one of the readings: breaks some reading: A False, B True.
  - instrument_type=cheque, instrument_date=2025-11-29, presentation_date=2026-02-28 -> payment_made=True
  - instrument_type=cheque, instrument_date=2025-11-30, presentation_date=2026-02-28 -> payment_made=True
  - instrument_type=cheque, instrument_date=2026-01-31, presentation_date=2026-04-30 -> payment_made=True
