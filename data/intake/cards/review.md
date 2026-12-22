# Review: RBI (Commercial Banks - Credit Cards and Debit Cards: Issuance and Conduct) Directions, 2025

- Clauses: 157 checkable, 134 not checkable, 15 unsure.
- Rules: 42. The two encodings differ on 15.
- Until you choose, both encodings count: a program breaks a rule only if it breaks every reading of both.
- Until you approve a rule, it proves nothing.

## total-amount-due

**Not approved.**

> Total Amount Due is the total amount (net of credit received during the billing cycle, if any) payable by the cardholder as per the credit card statement generated at the end of a billing cycle.
> (para 5)

| Name | What it is |
| --- | --- |
| amount_payable | Amount payable by the cardholder at the end of the billing cycle, before any credit received during the cycle is taken into account. |
| credit_received | Credit received in the card account during the billing cycle; 0 if there was none. |
| total_amount_due (outcome) | Total Amount Due the program shows on the credit card statement. |

**Cases** ("or" marks readings that differ)

| amount_payable | credit_received | The rule allows |
| --- | --- | --- |
| 10000.00 | 0 | total_amount_due: must be 10000.00 |
| 10000.00 | 0.01 | total_amount_due: must be 9999.99 |
| 10000.00 | 2500.50 | total_amount_due: must be 7499.50 |
| 10000.00 | 9999.99 | total_amount_due: must be 0.01 |
| 10000.00 | 10000.00 | total_amount_due: must be 0.00 |
| 10000.00 | 10000.01 | total_amount_due: must be -0.01 or must be 0 |
| 10000.00 | 12000.00 | total_amount_due: must be -2000.00 or must be 0 |
| 1234.56 | 234.07 | total_amount_due: must be 1000.49 |
| 0 | 0 | total_amount_due: must be 0 |
| 0 | 500.00 | total_amount_due: must be -500.00 or must be 0 |

## unsolicited-card-issue

**Not approved.**

> The issue of unsolicited cards / upgradation is strictly prohibited.
> (para 11)

| Name | What it is |
| --- | --- |
| issue_type | What the card-issuer is about to do: the kind of card issue, or an upgradation of an existing card. |
| request_form | Form in which the customer asked for this particular card or upgradation. |
| carried_out (outcome) | Whether the program issued the card or made the upgradation. |

**Cases** ("or" marks readings that differ)

| issue_type | request_form | The rule allows |
| --- | --- | --- |
| first_card | written_request | carried_out: anything |
| first_card | digital_request | carried_out: anything |
| first_card | oral_request | carried_out: must be False |
| first_card | none | carried_out: must be False |
| upgradation | oral_request | carried_out: anything or must be False |

**Not covered by this rule**

- A re-issued card counts as a replacement only if the old card was lost, blocked or suspended temporarily, and the interface does not say whether a suspension was temporary.

## unsolicited-card-penalty

**Not approved.**

> In case, an unsolicited card is issued / existing card upgraded and activated without the explicit consent of the recipient and the latter is billed for the same, the card-issuer shall not only reverse the charges forthwith, but also pay a penalty without demur to the recipient amounting to twice the value of the charges reversed.
> (para 11)

| Name | What it is |
| --- | --- |
| issue_type | What the card-issuer did: the kind of card issue, or an upgradation of an existing card. |
| request_form | Form in which the recipient asked for this particular card or upgradation. |
| activated | Whether the issued or upgraded card was activated. |
| consent | Consent of the recipient to the card or upgradation and its activation. |
| charges_billed | Charges billed to the recipient for the card or upgradation; 0 if nothing was billed. |
| charges_reversed (outcome) | Charges the program reversed; 0 if none. |
| penalty (outcome) | Penalty the program paid to the recipient, not counting the charges reversed; 0 if none. |

**Cases** ("or" marks readings that differ)

| issue_type | request_form | activated | consent | charges_billed | The rule allows |
| --- | --- | --- | --- | --- | --- |
| first_card | written_request | True | none | 500.00 | charges_reversed: anything; penalty: anything |
| first_card | digital_request | True | none | 500.00 | charges_reversed: anything; penalty: anything |
| first_card | oral_request | True | none | 500.00 | charges_reversed: at least 500.00; penalty: at least 1000.00 |
| first_card | none | True | none | 500.00 | charges_reversed: at least 500.00; penalty: at least 1000.00 |
| upgradation | written_request | True | none | 500.00 | charges_reversed: anything or at least 500.00; penalty: anything or at least 1000.00 |
| upgradation | digital_request | True | none | 500.00 | charges_reversed: anything or at least 500.00; penalty: anything or at least 1000.00 |
| first_card | none | True | explicit | 0.01 | charges_reversed: anything or at least 0.01; penalty: anything or at least 0.02 |
| first_card | none | True | explicit | 999.99 | charges_reversed: anything or at least 999.99; penalty: anything or at least 1999.98 |
| first_card | none | True | implied | 0.01 | charges_reversed: at least 0.01; penalty: at least 0.02 |
| first_card | none | True | implied | 999.99 | charges_reversed: at least 999.99; penalty: at least 1999.98 |

**The two encodings differ**

- Whether an outcome breaks one of the readings: breaks some reading: A True, B False.
  - issue_type=first_card, request_form=none, activated=True, consent=explicit, charges_billed=0.01 -> charges_reversed=0.00, penalty=0.00
  - issue_type=first_card, request_form=none, activated=True, consent=explicit, charges_billed=0.01 -> charges_reversed=0.00, penalty=0.01
  - issue_type=first_card, request_form=none, activated=True, consent=explicit, charges_billed=0.01 -> charges_reversed=0.00, penalty=0.02

**Not covered by this rule**

- The charges must be reversed forthwith, and the interface has no date for the billing or the reversal.
- The charges must be reversed forthwith, but the interface has no date for the billing or the reversal.
- The penalty must be paid without demur, and the interface has no output for objections, conditions or delay in paying it.
- The penalty must be paid without demur, but the interface has no output for when it was paid or whether the card-issuer contested it.

## activation-consent-request

**Not approved.**

> Card-issuers shall seek One Time Password (OTP) based consent from the cardholder for activating a credit card, if the same has not been activated by the customer for more than 30 days from the date of issuance.
> (para 11)

| Name | What it is |
| --- | --- |
| issue_date | Day the credit card was issued. |
| check_date | Day on which the program looks at the card. |
| activated | Whether the customer has activated the card by the check date. |
| otp_consent_sought (outcome) | Whether the program asked the cardholder for One Time Password based consent to activate the card. |

**Cases** ("or" marks readings that differ)

| issue_date | check_date | activated | The rule allows |
| --- | --- | --- | --- |
| 2026-01-01 | 2026-01-01 | False | otp_consent_sought: anything |
| 2026-01-01 | 2026-01-01 | True | otp_consent_sought: anything |
| 2026-01-01 | 2026-01-31 | False | otp_consent_sought: anything or must be True |
| 2026-01-01 | 2026-02-01 | False | otp_consent_sought: must be True |
| 2026-01-01 | 2026-02-02 | False | otp_consent_sought: must be True |
| 2026-02-10 | 2026-03-12 | False | otp_consent_sought: anything or must be True |

**Not covered by this rule**

- For a business credit card issued on the application of a corporate or business entity, the consent must be sought from that entity unless the agreement specifies otherwise, but the interface has no input for the card being a business card, the agreement or who was asked.
- For business credit cards the consent must be sought from the corporate or business entity unless the agreement says otherwise, and the interface has no input for the kind of card or the agreement.
- The consent must be sought from the principal cardholder and not from an add-on cardholder, and the interface does not say who was asked.
- The consent must be sought from the principal cardholder and not from an add-on cardholder, but the interface does not say who was asked.
- The text sets no time by which consent must be sought once 30 days have passed, and the interface has no output for the day it was sought.

## inactivated-card-closure

**Not approved.**

> If no consent is received for activating the card, the card-issuer is required to close the credit card account without any cost to the customer within seven working days from the date of seeking confirmation from the customer and shall also intimate the customer that the credit card account has been closed.
> (para 11)

> If no consent is received for activating the card, card-issuers shall close the credit card account without any cost to the customer within seven working days from date of seeking confirmation from the customer.
> (para 11)

> In case of a renewed or replaced card, the closure of an inactivated card shall be subject to payment of all dues by the cardholder.
> (para 11)

| Name | What it is |
| --- | --- |
| consent_received | Whether the customer gave consent to activate the card after the card-issuer sought confirmation. |
| issue_type | Kind of issue by which the customer got the card. |
| dues_unpaid | Dues on the card account that the cardholder has not paid; 0 if none. |
| account_closed (outcome) | Whether the program closed the credit card account. |
| working_days_to_close (outcome) | Working days from the day confirmation was sought from the customer to the day the account was closed; 0 if it was not closed. |
| closure_cost (outcome) | Amount the program charged the customer for the closure; 0 if none. |
| customer_intimated (outcome) | Whether the program told the customer that the account has been closed. |

**Cases** ("or" marks readings that differ)

| consent_received | issue_type | dues_unpaid | The rule allows |
| --- | --- | --- | --- |
| False | first_card | 0 | account_closed: must be True; working_days_to_close: at most 6 or at most 7; closure_cost: at most 0; customer_intimated: must be True |
| False | first_card | 0.01 | account_closed: must be True; working_days_to_close: at most 6 or at most 7; closure_cost: at most 0; customer_intimated: must be True |
| False | renewal_on_expiry | 0 | account_closed: must be True; working_days_to_close: at most 6 or at most 7; closure_cost: at most 0; customer_intimated: anything or must be True |
| False | renewal_on_expiry | 0.01 | account_closed: anything or must be False; working_days_to_close: anything; closure_cost: at most 0; customer_intimated: anything |
| False | renewal_on_expiry | 2500.00 | account_closed: anything or must be False; working_days_to_close: anything; closure_cost: at most 0; customer_intimated: anything |
| False | replacement_account_relationship_change | 0 | account_closed: must be True; working_days_to_close: at most 6 or at most 7; closure_cost: at most 0; customer_intimated: anything or must be True |
| True | first_card | 0 | account_closed: anything; working_days_to_close: anything; closure_cost: anything; customer_intimated: anything |
| True | first_card | 0.01 | account_closed: anything; working_days_to_close: anything; closure_cost: anything; customer_intimated: anything |

**The two encodings differ**

- Whether an outcome breaks one of the readings: breaks some reading: A False, B True.
  - consent_received=False, issue_type=first_card, dues_unpaid=0 -> account_closed=True, working_days_to_close=7, closure_cost=0.00, customer_intimated=True
  - consent_received=False, issue_type=first_card, dues_unpaid=0 -> account_closed=True, working_days_to_close=7, closure_cost=-0.01, customer_intimated=True
  - consent_received=False, issue_type=first_card, dues_unpaid=0.01 -> account_closed=True, working_days_to_close=7, closure_cost=0.00, customer_intimated=True

**Not covered by this rule**

- Closure of a renewed or replaced card is subject to payment of all dues, and the interface does not say when the dues were paid, which matters if that was after confirmation was sought.
- Closure of a renewed or replaced card is subject to payment of all dues, but the interface does not say when dues were paid if that was after confirmation was sought.
- The closure in paragraph 11(6) follows a card not having been activated for more than 30 days from issuance, but the interface has no issue date or activation status.
- The duty in paragraph 11(4) to close the account and intimate the customer is stated for an unsolicited card, but the interface does not say whether the card was unsolicited.
- The duty to intimate the customer of the closure is stated for unsolicited cards, and the interface does not say whether the card was unsolicited.

## overlimit-use

**Not approved.**

> Card-issuers shall ensure that the credit limit as sanctioned and advised to the cardholder is not breached at any point in time without seeking explicit consent from the cardholder.
> (para 12)

> Usage of a credit card beyond the sanctioned credit limit (i.e., overlimit) requires prior explicit consent of the cardholder, as a fraud minimisation mechanism.
> (para 12)

> Unless explicit consent has been obtained from the cardholder for the overlimit facility, no overlimit can either be provided or overlimit charges be levied.
> (para 12)

| Name | What it is |
| --- | --- |
| credit_limit | Credit limit sanctioned and advised to the cardholder. |
| used_before | Amount outstanding on the card before the transaction, not including the interest, charges and fees given separately. |
| interest_and_charges | Interest, charges and fees outstanding on the card before the transaction. |
| transaction_amount | Amount of the transaction the cardholder is attempting. |
| overlimit_consent | Consent of the cardholder to the overlimit facility, and when it was given. |
| transaction_approved (outcome) | Whether the program let the transaction go through. |
| overlimit_charge (outcome) | Overlimit charge the program levied; 0 if none. |

**Cases** ("or" marks readings that differ)

| credit_limit | used_before | interest_and_charges | transaction_amount | overlimit_consent | The rule allows |
| --- | --- | --- | --- | --- | --- |
| 100000.00 | 90000.00 | 0 | 9999.99 | explicit_before_transaction | transaction_approved: anything; overlimit_charge: at most 0 |
| 100000.00 | 90000.00 | 0 | 9999.99 | explicit_after_transaction | transaction_approved: anything; overlimit_charge: at most 0 |
| 100000.00 | 90000.00 | 0 | 10000.01 | explicit_before_transaction | transaction_approved: anything; overlimit_charge: anything |
| 100000.00 | 90000.00 | 0 | 10000.01 | explicit_after_transaction | transaction_approved: must be False; overlimit_charge: anything or at most 0 |
| 100000.00 | 90000.00 | 0 | 10000.01 | implied | transaction_approved: must be False; overlimit_charge: at most 0 |
| 100000.00 | 90000.00 | 0 | 10000.01 | none | transaction_approved: must be False; overlimit_charge: at most 0 |
| 100000.00 | 90000.00 | 0.01 | 10000.01 | explicit_before_transaction | transaction_approved: anything; overlimit_charge: anything |
| 100000.00 | 90000.00 | 0.01 | 10000.01 | explicit_after_transaction | transaction_approved: must be False; overlimit_charge: anything or at most 0 |

**Not covered by this rule**

- The credit limit must not be breached at any point in time without explicit consent, but the interface covers only a breach by a transaction the cardholder attempts.
- The credit limit must not be breached at any point in time, and the interface covers only a breach by a transaction being attempted, not one by other means such as a later adjustment or a reduced limit.

## overlimit-option

**Not approved.**

> a cardholder shall be given an option to enable or disable the option of overlimit through transaction control mechanism available on card-issuer’s platforms such as internet, mobile banking, or any other suitable medium.
> (para 12)

| Name | What it is |
| --- | --- |
| requested_setting | What the cardholder asked for, through the transaction control mechanism, for the overlimit option. |
| overlimit_enabled (outcome) | Whether the overlimit option is on for the card after the program handled the request. |

**Cases** ("or" marks readings that differ)

| requested_setting | The rule allows |
| --- | --- |
| enable | overlimit_enabled: must be True |
| disable | overlimit_enabled: must be False |

**Not covered by this rule**

- The option must be available through a transaction control mechanism on the card-issuer's platforms such as internet or mobile banking or another suitable medium, and the interface has no output for whether or where it is offered.
- The option must be available through a transaction control mechanism on the card-issuer's platforms such as internet, mobile banking or any other suitable medium, but the interface has no output for whether or where it is offered.

## closure-on-request

**Not approved.**

> Any request for closure of a credit card shall be honoured within seven working days by the credit card-issuer, subject to payment of all dues by the cardholder.
> (para 19)

> In such cases, the prescribed timeline of seven working days shall be calculated after excluding the number of days taken by the cardholder to clear the outstanding dues.
> (para 19)

| Name | What it is |
| --- | --- |
| dues_unpaid | Dues on the card account that the cardholder has still not paid; 0 if none. |
| working_days_to_clear_dues | Working days the cardholder took to clear the dues that were outstanding when the closure request was received; 0 if there were none. |
| account_closed (outcome) | Whether the program closed the credit card account after the request. |
| working_days_to_close (outcome) | All working days from the day the closure request was received to the day the account was closed, with nothing taken out; 0 if it was not closed. |

**Cases** ("or" marks readings that differ)

| dues_unpaid | working_days_to_clear_dues | The rule allows |
| --- | --- | --- |
| 0 | 0 | account_closed: must be True; working_days_to_close: at most 6 or at most 7 |
| 0 | 1 | account_closed: must be True; working_days_to_close: at most 7 or at most 8 |
| 0 | 2 | account_closed: must be True; working_days_to_close: at most 8 or at most 9 |
| 0 | 6 | account_closed: must be True; working_days_to_close: at most 12 or at most 13 |
| 0 | 7 | account_closed: must be True; working_days_to_close: at most 13 or at most 14 |
| 0 | 8 | account_closed: must be True; working_days_to_close: at most 14 or at most 15 |
| 0 | 20 | account_closed: must be True; working_days_to_close: at most 26 or at most 27 |
| 0.01 | 0 | account_closed: anything or must be False; working_days_to_close: anything |
| 0.01 | 1 | account_closed: anything or must be False; working_days_to_close: anything |
| 0 | 30 | account_closed: must be True; working_days_to_close: at most 36 or at most 37 |

**Not covered by this rule**

- The card-issuer must not insist on a closure request by post or other means that may delay its receipt, and the interface has no output for this.
- The card-issuer must report the closure of the account suitably to the Credit Information Companies, and the interface has no output for this.
- The cardholder must be able to submit the closure request through multiple channels, and the interface has no input or output for the channel.
- The text excludes the number of days the cardholder took to clear the dues without saying working days, but the interface gives only the working days taken and not the calendar days.
- Where dues are outstanding the card-issuer must advise the cardholder to pay them so that the closure can be completed, and the interface has no output for this.
- Where dues are outstanding the card-issuer must give the cardholder their details on receipt of the closure request, without waiting for the billing cycle to end, and the interface has no output for this.

## closure-delay-penalty

**Not approved.**

> Failure on the part of the card-issuers to complete the process of closure within seven working days shall result in a penalty of ₹500 per calendar day of delay payable to the cardholder, till the closure of the account provided there is no outstanding in the account.
> (para 19)

| Name | What it is |
| --- | --- |
| closure_due_date | Last day of the time the card-issuer had to complete the closure, worked out with working days and any excluded days already counted. |
| closure_date | Day the account was closed, or the day of the computation if it is still open. |
| dues_unpaid | Amount outstanding in the account after the closure due date; 0 if none. |
| penalty (outcome) | Penalty the program pays to the cardholder for the closure, in rupees; 0 if none. |

**Cases** ("or" marks readings that differ)

| closure_due_date | closure_date | dues_unpaid | The rule allows |
| --- | --- | --- | --- |
| 2026-03-10 | 2026-03-09 | 0 | penalty: anything |
| 2026-03-10 | 2026-03-09 | 0.01 | penalty: anything |
| 2026-03-10 | 2026-03-11 | 0 | penalty: anything or at least 500 |
| 2026-03-10 | 2026-03-12 | 0 | penalty: at least 1000 or at least 500 |
| 2026-03-10 | 2026-03-13 | 0 | penalty: at least 1000 or at least 1500 |
| 2026-03-10 | 2026-03-17 | 0 | penalty: at least 3000 or at least 3500 |
| 2026-03-10 | 2026-04-09 | 0 | penalty: at least 14500 or at least 15000 |
| 2026-02-27 | 2026-02-28 | 0 | penalty: anything or at least 500 |
| 2026-02-27 | 2026-03-01 | 0 | penalty: at least 1000 or at least 500 |
| 2026-02-27 | 2026-03-02 | 0 | penalty: at least 1000 or at least 1500 |

**Not covered by this rule**

- The penalty depends on there being no outstanding in the account, and the interface gives one amount without the days on which it was outstanding, so a delay partly with and partly without dues cannot be told apart.
- The penalty is payable per day of delay provided there is no outstanding in the account, but the interface does not say on which days of the delay an amount was outstanding or when it was cleared.

## closure-notice

**Not approved.**

> Subsequent to the closure of credit card, the cardholder shall be immediately notified about the closure through email, SMS, etc.
> (para 19)

| Name | What it is |
| --- | --- |
| account_closed | Whether the credit card has been closed. |
| closure_date | Day the credit card was closed, if it was. |
| notice_sent (outcome) | Whether the program notified the cardholder about the closure. |
| notice_date (outcome) | Day the program notified the cardholder, if it did. |

**Cases** ("or" marks readings that differ)

| account_closed | closure_date | The rule allows |
| --- | --- | --- |
| True | 2026-03-10 | notice_sent: must be True; notice_date: from 2026-03-10 to 2026-03-10 or from 2026-03-10 to 2026-03-11 |
| True | 2026-02-28 | notice_sent: must be True; notice_date: from 2026-02-28 to 2026-02-28 or from 2026-02-28 to 2026-03-01 |
| True | 2026-03-14 | notice_sent: must be True; notice_date: from 2026-03-14 to 2026-03-14 or from 2026-03-14 to 2026-03-15 |
| True | 2026-12-31 | notice_sent: must be True; notice_date: from 2026-12-31 to 2026-12-31 or from 2026-12-31 to 2027-01-01 |
| False | 2026-03-10 | notice_sent: anything; notice_date: anything |
| False | 2026-02-28 | notice_sent: anything; notice_date: anything |
| True | 2025-11-28 | notice_sent: must be True; notice_date: from 2025-11-28 to 2025-11-28 or from 2025-11-28 to 2025-11-29 |
| True | 2025-12-31 | notice_sent: must be True; notice_date: from 2025-12-31 to 2025-12-31 or from 2025-12-31 to 2026-01-01 |
| True | 2026-01-09 | notice_sent: must be True; notice_date: from 2026-01-09 to 2026-01-09 or from 2026-01-09 to 2026-01-10 |
| True | 2026-01-10 | notice_sent: must be True; notice_date: from 2026-01-10 to 2026-01-10 or from 2026-01-10 to 2026-01-11 |

**Not covered by this rule**

- The notice must be given through email, SMS or similar means, and the interface has no output for the channel used.
- The notice must be given through email, SMS, etc., but the interface has no output for the channel used.
- The notice must be immediate, and the interface gives only days, not the times of the closure and the notice.
- The notice must be immediate, but the interface gives only the days of closure and notice and not the times.

## closure-request-channel

**Not approved.**

> Cardholders shall be provided option to submit request for closure of credit card account through multiple channels such as helpline, dedicated email-id, Interactive Voice Response (IVR), prominently visible link on the website, internet banking, mobile-app or any other mode.
> (para 19)

| Name | What it is |
| --- | --- |
| request_channel | Channel through which the cardholder submits the closure request. |
| request_accepted (outcome) | Whether the program took the closure request in through that channel. |

**Cases** ("or" marks readings that differ)

| request_channel | The rule allows |
| --- | --- |
| helpline | request_accepted: anything or must be True |
| dedicated_email | request_accepted: anything or must be True |

**The two encodings differ**

- Whether an outcome is a proven break: breaks every reading: A False, B True.
  - request_channel=helpline -> request_accepted=False
  - request_channel=dedicated_email -> request_accepted=False
  - request_channel=ivr -> request_accepted=False

**Not covered by this rule**

- Cardholders must be given multiple channels, but no input says which other channels the card-issuer offers.
- The link on the website must be prominently visible, but nothing in the interface records its prominence.
- The link on the website must be prominently visible, but there is no input or output for its prominence.
- The option must be offered through multiple channels, but nothing in the interface shows the full set of channels the issuer offers.

## closure-request-resubmission

**Not approved.**

> The card-issuer shall not insist on sending a closure request through post or any other means which may result in the delay of receipt of the request.
> (para 19)

| Name | What it is |
| --- | --- |
| request_channel | Channel through which the cardholder first submitted the closure request. |
| means_insisted_on (outcome) | Means by which the program insisted the closure request be sent before acting on it; delay refers to the receipt of the request. |

**Cases** ("or" marks readings that differ)

| request_channel | The rule allows |
| --- | --- |
| helpline | means_insisted_on: one of ['none', 'other_means_without_delay'] |
| dedicated_email | means_insisted_on: one of ['none', 'other_means_without_delay'] |

**Not covered by this rule**

- The text bars insisting on means which may result in delay, but the interface records only means with or without delay, not whether a means that caused none could have done so.

## closure-dues-details

**Not approved.**

> In case payment towards dues is outstanding, the card-issuer shall provide details regarding such outstanding dues to the cardholder upon receipt of the closure request without waiting for completion of the billing cycle and accordingly advise him / her to make payment in order to complete the closure process.
> (para 19)

| Name | What it is |
| --- | --- |
| request_date | Day the closure request was received. |
| billing_cycle_end | Last day of the billing cycle in which the closure request was received. |
| dues_at_request | Dues outstanding on the card account when the closure request was received; 0 if none. |
| details_provided (outcome) | Whether the program gave the cardholder details of the outstanding dues. |
| details_date (outcome) | Day the program gave those details, if it did. |
| payment_advised (outcome) | Whether the program advised the cardholder to pay the dues in order to complete the closure. |

**Cases** ("or" marks readings that differ)

| request_date | billing_cycle_end | dues_at_request | The rule allows |
| --- | --- | --- | --- |
| 2026-01-10 | 2026-01-10 | 0 | details_provided: anything; details_date: anything; payment_advised: anything |
| 2026-01-10 | 2026-01-10 | 0.01 | details_provided: must be True; details_date: at most 2026-01-10 or from 2026-01-10 to 2026-01-10; payment_advised: must be True |
| 2026-01-10 | 2026-01-10 | 1 | details_provided: must be True; details_date: at most 2026-01-10 or from 2026-01-10 to 2026-01-10; payment_advised: must be True |
| 2026-01-10 | 2026-01-11 | 0 | details_provided: anything; details_date: anything; payment_advised: anything |
| 2026-01-10 | 2026-01-11 | 0.01 | details_provided: must be True; details_date: at most 2026-01-10 or at most 2026-01-11 or from 2026-01-10 to 2026-01-10 or from 2026-01-10 to 2026-01-11; payment_advised: must be True |
| 2026-01-10 | 2026-01-11 | 1 | details_provided: must be True; details_date: at most 2026-01-10 or at most 2026-01-11 or from 2026-01-10 to 2026-01-10 or from 2026-01-10 to 2026-01-11; payment_advised: must be True |
| 2026-01-10 | 2026-01-12 | 0.01 | details_provided: must be True; details_date: at most 2026-01-10 or at most 2026-01-11 or at most 2026-01-12 or from 2026-01-10 to 2026-01-10 or from 2026-01-10 to 2026-01-11 or from 2026-01-10 to 2026-01-12; payment_advised: must be True |
| 2026-01-10 | 2026-01-12 | 1 | details_provided: must be True; details_date: at most 2026-01-10 or at most 2026-01-11 or at most 2026-01-12 or from 2026-01-10 to 2026-01-10 or from 2026-01-10 to 2026-01-11 or from 2026-01-10 to 2026-01-12; payment_advised: must be True |
| 2026-01-10 | 2026-01-25 | 0.01 | details_provided: must be True; details_date: at most 2026-01-10 or at most 2026-01-24 or at most 2026-01-25 or from 2026-01-10 to 2026-01-10 or from 2026-01-10 to 2026-01-24 or from 2026-01-10 to 2026-01-25; payment_advised: must be True |
| 2026-01-10 | 2026-01-25 | 1 | details_provided: must be True; details_date: at most 2026-01-10 or at most 2026-01-24 or at most 2026-01-25 or from 2026-01-10 to 2026-01-10 or from 2026-01-10 to 2026-01-24 or from 2026-01-10 to 2026-01-25; payment_advised: must be True |

**The two encodings differ**

- Whether an outcome is a proven break: breaks every reading: A True, B False.
  - request_date=2026-01-10, billing_cycle_end=2026-01-10, dues_at_request=0.01 -> details_provided=True, details_date=2026-01-09, payment_advised=True
  - request_date=2026-01-10, billing_cycle_end=2026-01-10, dues_at_request=1 -> details_provided=True, details_date=2026-01-09, payment_advised=True
  - request_date=2026-01-10, billing_cycle_end=2026-01-10, dues_at_request=5000 -> details_provided=True, details_date=2026-01-09, payment_advised=True

**Not covered by this rule**

- The advice to pay follows on the details given upon receipt of the request, but there is no output for the day the advice was given.
- The cardholder must be advised to pay upon receipt of the request along with the details, but no output gives the day of that advice.
- The details must be about the dues outstanding, but no output gives their content or the amount stated.
- The issuer must give details regarding the outstanding dues, but there is no output for what the details contained or whether they were correct.

## closure-cic-report

**Not approved.**

> The card-issuer shall also report to CICs suitably about the closure of the card account.
> (para 19)

| Name | What it is |
| --- | --- |
| account_closed | Whether the card account has been closed. |
| closure_reported (outcome) | Whether the program reported the card account as closed to the Credit Information Companies (CICs). |

**Cases** ("or" marks readings that differ)

| account_closed | The rule allows |
| --- | --- |
| True | closure_reported: must be True |
| False | closure_reported: anything or must be False |

**Not covered by this rule**

- Paragraph 11(7) bars reporting credit information on a new card account before the card is activated, but no input says whether the card was activated.
- The closure must be reported suitably, but no output gives the content or manner of the report.
- The report must go to the CICs, but no output says which of them received it.
- The report to the CICs must be made suitably, but there is no output for its content, manner or timing.

## unused-card-closure-start

**Not approved.**

> If a credit card has not been used for a period of more than one year, the process to close the card shall be initiated after intimating the cardholder.
> (para 20)

| Name | What it is |
| --- | --- |
| last_transaction_date | Day of the latest financial transaction on the card; the card's issue date if there has been none. |
| last_cardholder_process_date | Day of the latest process initiated by the cardholder, such as generation of statement, change of PIN or change in transaction controls; the card's issue date if there has been none. |
| last_other_call_date | Day of the latest call to the customer care centre for any other reason; the card's issue date if there has been none. |
| check_date | Day on which the program looks at the card. |
| closure_process_started (outcome) | Whether the program initiated the process to close the card. |
| intimation (outcome) | Whether the program intimated the cardholder about the closure process, and when relative to its start. |

**Cases** ("or" marks readings that differ)

| last_transaction_date | last_cardholder_process_date | last_other_call_date | check_date | The rule allows |
| --- | --- | --- | --- | --- |
| 2024-12-15 | 2024-09-06 | 2024-09-06 | 2025-12-13 | closure_process_started: anything or must be False; intimation: anything |
| 2024-09-06 | 2024-12-15 | 2024-09-06 | 2025-12-13 | closure_process_started: anything or must be False; intimation: anything |
| 2024-12-15 | 2024-09-06 | 2024-09-06 | 2025-12-15 | closure_process_started: anything or must be False or must be True; intimation: anything or must be before_start |
| 2024-09-06 | 2024-12-15 | 2024-09-06 | 2025-12-15 | closure_process_started: anything or must be False or must be True; intimation: anything or must be before_start |
| 2024-12-15 | 2024-09-06 | 2024-09-06 | 2025-12-16 | closure_process_started: anything or must be True; intimation: must be before_start |
| 2024-09-06 | 2024-12-15 | 2024-09-06 | 2025-12-16 | closure_process_started: anything or must be True; intimation: must be before_start |

**The two encodings differ**

- Whether an outcome is a proven break: breaks every reading: A False, B True.
  - last_transaction_date=2024-12-15, last_cardholder_process_date=2024-09-06, last_other_call_date=2024-09-06, check_date=2025-12-16 -> closure_process_started=False, intimation=before_start
  - last_transaction_date=2024-09-06, last_cardholder_process_date=2024-12-15, last_other_call_date=2024-09-06, check_date=2025-12-16 -> closure_process_started=False, intimation=before_start
  - last_transaction_date=2024-12-15, last_cardholder_process_date=2024-09-06, last_other_call_date=2025-12-11, check_date=2025-12-16 -> closure_process_started=False, intimation=before_start
- Whether an outcome breaks one of the readings: breaks some reading: A False, B True.
  - last_transaction_date=2028-02-29, last_cardholder_process_date=2027-11-21, last_other_call_date=2027-11-21, check_date=2029-02-28 -> closure_process_started=False, intimation=before_start
  - last_transaction_date=2028-02-29, last_cardholder_process_date=2027-11-21, last_other_call_date=2027-11-21, check_date=2029-02-28 -> closure_process_started=False, intimation=after_start
  - last_transaction_date=2028-02-29, last_cardholder_process_date=2027-11-21, last_other_call_date=2027-11-21, check_date=2029-02-28 -> closure_process_started=False, intimation=not_sent
- Whether an outcome breaks one of the readings: breaks some reading: A True, B False.
  - last_transaction_date=2028-02-29, last_cardholder_process_date=2027-11-21, last_other_call_date=2027-11-21, check_date=2029-03-01 -> closure_process_started=True, intimation=before_start
  - last_transaction_date=2027-11-21, last_cardholder_process_date=2028-02-29, last_other_call_date=2027-11-21, check_date=2029-03-01 -> closure_process_started=True, intimation=before_start
  - last_transaction_date=2028-02-29, last_cardholder_process_date=2027-11-21, last_other_call_date=2029-02-24, check_date=2029-03-01 -> closure_process_started=True, intimation=before_start

**Not covered by this rule**

- A card not activated within 30 days of issue falls under the separate consent and closure procedure of paragraph 11(6), but no input says whether the card was activated.
- For business credit cards the intimation must go to the principal account holder unless the agreement specifies otherwise (paragraph 11(6), Explanation (ii)), but the interface has no input for the type of card or the agreement and no output for who was intimated.
- For business credit cards the intimation under paragraph 20 must go to the principal account holder unless the agreement specifies otherwise (paragraph 11(6), Explanation (ii)), but there is no input for the type of card or the agreement and no output for who was intimated.

## card-use

**Not approved.**

> In addition to financial transactions, any process initiated by the cardholder such as generation of statement, change of PIN, change in transaction controls, etc., shall be considered for treating a card as ‘used’.
> (para 20)

> any calls made to the customer care centre, for reasons other than those cited above, shall not be considered towards usage of a card.
> (para 20)

| Name | What it is |
| --- | --- |
| activity | What the activity on the card account was. |
| initiated_by_cardholder | Whether the cardholder initiated the activity. |
| via_customer_care_call | Whether the activity took place through a call to the customer care centre. |
| counted_as_use (outcome) | Whether the program counted the activity as use of the card. |

**Cases** ("or" marks readings that differ)

| activity | initiated_by_cardholder | via_customer_care_call | The rule allows |
| --- | --- | --- | --- |
| financial_transaction | True | True | counted_as_use: must be True |
| financial_transaction | True | False | counted_as_use: must be True |
| financial_transaction | False | True | counted_as_use: must be False or must be True |
| financial_transaction | False | False | counted_as_use: must be False or must be True |
| general_enquiry | True | True | counted_as_use: must be False |
| general_enquiry | True | False | counted_as_use: anything or must be False or must be True |
| general_enquiry | False | True | counted_as_use: must be False |
| general_enquiry | False | False | counted_as_use: anything or must be False |
| statement_generation | False | True | counted_as_use: anything or must be False |
| complaint | True | False | counted_as_use: anything or must be False or must be True |

**The two encodings differ**

- Whether an outcome is a proven break: breaks every reading: A True, B False.
  - activity=general_enquiry, initiated_by_cardholder=False, via_customer_care_call=False -> counted_as_use=True
  - activity=statement_generation, initiated_by_cardholder=False, via_customer_care_call=True -> counted_as_use=True
  - activity=statement_generation, initiated_by_cardholder=False, via_customer_care_call=False -> counted_as_use=True

## inactive-card-closure

**Not approved.**

> If no reply is received from the cardholder within a period of 30 days, the card account shall be closed by the card-issuer, subject to payment of all dues by the cardholder.
> (para 20)

| Name | What it is |
| --- | --- |
| last_use_date | Day the card was last used. |
| intimation_date | Day the cardholder was intimated about the closure process; empty if not intimated. |
| reply_received | Whether the cardholder has replied to the intimation. |
| reply_date | Day the cardholder's reply was received; empty if there is none. |
| outstanding_dues | Dues on the card account unpaid on the as-of date. |
| as_of_date | Day on which the program decides about the account. |
| account_closed (outcome) | Whether the program closed the card account on the as-of date. |

**Cases** ("or" marks readings that differ)

| last_use_date | intimation_date | reply_received | reply_date | outstanding_dues | as_of_date | The rule allows |
| --- | --- | --- | --- | --- | --- | --- |
| 2024-12-01 | 2026-01-10 | True | 2026-01-10 | 0 | 2026-02-08 | account_closed: anything or must be False |
| 2024-12-01 | 2026-01-10 | True | 2026-01-10 | 0 | 2026-02-09 | account_closed: anything or must be False |
| 2024-12-01 | 2026-01-10 | True | 2026-02-09 | 0 | 2026-02-09 | account_closed: anything or must be False or must be True |
| 2024-12-01 | 2026-01-10 | True | 2026-02-09 | 0 | 2026-02-10 | account_closed: anything or must be False or must be True |
| 2024-12-01 | 2026-01-10 | True | 2026-02-10 | 0 | 2026-02-10 | account_closed: anything or must be True |
| 2024-12-01 | 2026-01-10 | True | 2026-02-10 | 0 | 2026-02-11 | account_closed: anything or must be True |
| 2025-12-01 | 2026-12-10 | False | 2026-12-11 | 0 | 2026-12-10 | account_closed: must be False |
| 2025-12-01 | 2026-12-10 | False | 2026-12-11 | 0.01 | 2026-12-10 | account_closed: must be False |
| 2025-12-01 | 2026-12-10 | False | 2027-01-10 | 0 | 2027-01-09 | account_closed: must be False or must be True |
| 2025-12-01 | 2026-12-10 | False | 2027-01-11 | 0 | 2027-01-10 | account_closed: must be True |

**The two encodings differ**

- Whether an input can happen: A True, B False.
  - last_use_date=2024-12-01, intimation_date=2026-01-10, reply_received=False, reply_date=2026-01-10, outstanding_dues=0, as_of_date=2026-01-10
  - last_use_date=2024-12-01, intimation_date=2026-01-10, reply_received=False, reply_date=2026-01-10, outstanding_dues=0.01, as_of_date=2026-01-10
  - last_use_date=2024-12-01, intimation_date=2026-01-10, reply_received=False, reply_date=2026-01-10, outstanding_dues=500, as_of_date=2026-01-10
- Whether an outcome is a proven break: breaks every reading: A False, B True.
  - last_use_date=2024-12-01, intimation_date=2026-01-10, reply_received=True, reply_date=2026-02-10, outstanding_dues=0, as_of_date=2026-02-10 -> account_closed=False
  - last_use_date=2024-12-01, intimation_date=2026-01-10, reply_received=True, reply_date=2026-02-10, outstanding_dues=0, as_of_date=2026-02-11 -> account_closed=False
  - last_use_date=2024-12-01, intimation_date=2026-01-10, reply_received=True, reply_date=2026-02-10, outstanding_dues=0, as_of_date=2026-02-24 -> account_closed=False
- Whether an outcome is a proven break: breaks every reading: A True, B False.
  - last_use_date=2025-12-01, intimation_date=2026-11-30, reply_received=False, reply_date=2026-12-11, outstanding_dues=0, as_of_date=2026-12-10 -> account_closed=True
  - last_use_date=2025-12-01, intimation_date=2026-12-01, reply_received=False, reply_date=2026-12-12, outstanding_dues=0, as_of_date=2026-12-11 -> account_closed=True
  - last_use_date=2027-06-10, intimation_date=2028-06-08, reply_received=False, reply_date=2028-06-19, outstanding_dues=0, as_of_date=2028-06-18 -> account_closed=True
- Whether an outcome breaks one of the readings: breaks some reading: A False, B True.
  - last_use_date=2025-12-01, intimation_date=2026-11-30, reply_received=False, reply_date=2027-01-01, outstanding_dues=0, as_of_date=2026-12-31 -> account_closed=True
  - last_use_date=2025-12-01, intimation_date=2026-12-01, reply_received=False, reply_date=2027-01-02, outstanding_dues=0, as_of_date=2027-01-01 -> account_closed=True
  - last_use_date=2025-12-01, intimation_date=2026-11-01, reply_received=False, reply_date=2026-12-03, outstanding_dues=0, as_of_date=2026-12-02 -> account_closed=True
- Whether an input can happen: A False, B True.
  - last_use_date=2025-12-01, intimation_date=2026-12-01, reply_received=False, reply_date=2026-12-01, outstanding_dues=0, as_of_date=2026-11-30
  - last_use_date=2025-12-01, intimation_date=2026-12-02, reply_received=False, reply_date=2026-12-02, outstanding_dues=0, as_of_date=2026-12-01
  - last_use_date=2025-12-01, intimation_date=2026-12-03, reply_received=False, reply_date=2026-12-03, outstanding_dues=0, as_of_date=2026-12-02
- Whether an outcome breaks one of the readings: breaks some reading: A True, B False.
  - last_use_date=2025-12-01, intimation_date=2026-10-31, reply_received=False, reply_date=2026-12-02, outstanding_dues=0, as_of_date=2026-12-01 -> account_closed=False
  - last_use_date=2027-06-10, intimation_date=2028-05-10, reply_received=False, reply_date=2028-06-11, outstanding_dues=0, as_of_date=2028-06-10 -> account_closed=False
  - last_use_date=2026-12-15, intimation_date=2026-12-10, reply_received=False, reply_date=2028-01-15, outstanding_dues=0, as_of_date=2028-01-14 -> account_closed=False

**Not covered by this rule**

- The text does not say what the 30 days for a reply run from, and there is no input for the day the closure process was initiated, from which they might also be counted.

## closure-cic-update

**Not approved.**

> The information regarding the closure of card account shall also accordingly be updated with the Credit Information Company/ies within a period of 30 days.
> (para 20)

| Name | What it is |
| --- | --- |
| closure_date | Day the card account was closed. |
| closure_reason | Why the card account was closed. |
| cic_update_date (outcome) | Day the program updated the credit information companies about the closure. |

**Cases** ("or" marks readings that differ)

| closure_date | closure_reason | The rule allows |
| --- | --- | --- |
| 2025-12-15 | cardholder_request | cic_update_date: anything or at most 2026-01-13 or at most 2026-01-14 |
| 2025-12-15 | card_not_used | cic_update_date: at most 2026-01-13 or at most 2026-01-14 |
| 2026-01-01 | cardholder_request | cic_update_date: anything or at most 2026-01-30 or at most 2026-01-31 |
| 2026-01-01 | card_not_used | cic_update_date: at most 2026-01-30 or at most 2026-01-31 |
| 2026-01-31 | cardholder_request | cic_update_date: anything or at most 2026-03-01 or at most 2026-03-02 |
| 2026-01-31 | card_not_used | cic_update_date: at most 2026-03-01 or at most 2026-03-02 |
| 2028-02-01 | cardholder_request | cic_update_date: anything or at most 2028-03-01 or at most 2028-03-02 |
| 2028-02-01 | card_not_used | cic_update_date: at most 2028-03-01 or at most 2028-03-02 |
| 2025-11-28 | cardholder_request | cic_update_date: anything or at most 2025-12-27 or at most 2025-12-28 |
| 2025-11-28 | card_not_used | cic_update_date: at most 2025-12-27 or at most 2025-12-28 |

**Not covered by this rule**

- The information must be updated with the Credit Information Company or Companies, but no output says which of them were updated.
- The update must be made with the Credit Information Company or Companies, but the single update date does not show which companies, or whether all of them, were updated.

## minimum-amount-due

**Not approved.**

> The terms and conditions for payment of credit card dues, including the minimum amount due, shall be stipulated so as to ensure there is no negative amortization.
> (para 23)

> The Minimum Amount Due (MAD) for the month A shall be calculated in a way that it does not result in negative amortization. Accordingly, the MAD shall not be less than ₹250 (indicative figure), so as to avoid capitalisation of interest or other charges in the subsequent statement.
> (para 23)

| Name | What it is |
| --- | --- |
| interest_for_month | Interest payable for the month on the outstanding amount. |
| taxes_and_other_charges | Tax and other charges payable for the month along with the interest. |
| minimum_amount_due (outcome) | Minimum amount due the program set for the month. |

**Cases** ("or" marks readings that differ)

| interest_for_month | taxes_and_other_charges | The rule allows |
| --- | --- | --- |
| 200 | 50 | minimum_amount_due: at least 250 or at least 250.00 |
| 199.99 | 50 | minimum_amount_due: at least 249.99 |
| 200.01 | 50 | minimum_amount_due: at least 250.01 |
| 200.49 | 50 | minimum_amount_due: at least 250.49 |
| 200.50 | 50 | minimum_amount_due: at least 250.50 |
| 200.004 | 50 | minimum_amount_due: at least 250.00 or at least 250.004 |
| 200.005 | 50 | minimum_amount_due: at least 250.00 or at least 250.005 or at least 250.01 |
| 200 | 0 | minimum_amount_due: at least 200 or at least 200.00 |
| 0 | 50 | minimum_amount_due: at least 50 or at least 50.00 |
| 0.01 | 0 | minimum_amount_due: at least 0.01 |

**The two encodings differ**

- Whether an outcome is a proven break: breaks every reading: A True, B False.
  - interest_for_month=200.005, taxes_and_other_charges=50 -> minimum_amount_due=250.00
- Whether an outcome breaks one of the readings: breaks some reading: A True, B False.
  - interest_for_month=200.005, taxes_and_other_charges=50 -> minimum_amount_due=250.005

**Not covered by this rule**

- All terms and conditions for payment of card dues, not only the minimum amount due, must ensure there is no negative amortization, but the interface has no input or output for the other terms.
- All the terms and conditions for payment of card dues must ensure there is no negative amortization, but the interface covers only the minimum amount due and no other term.
- Capitalisation of interest or other charges in the subsequent statement must be avoided, but no output shows what the subsequent statement capitalised.

## days-past-due

**Not approved.**

> The number of 'days past due' and late payment charges shall, however, be computed from the payment due date mentioned in the credit card statement
> (para 23)

| Name | What it is |
| --- | --- |
| payment_due_date | Payment due date mentioned in the credit card statement. |
| as_of_date | Day for which the count is made. |
| account_past_due | Whether the account is past due on the as-of date. |
| days_past_due (outcome) | Number of days past due the program computed. |

**Cases** ("or" marks readings that differ)

| payment_due_date | as_of_date | account_past_due | The rule allows |
| --- | --- | --- | --- |
| 2026-01-31 | 2026-01-30 | False | days_past_due: anything or at most 0 |
| 2026-01-31 | 2026-01-31 | True | days_past_due: must be 0 or must be 1 |
| 2026-01-31 | 2026-01-31 | False | days_past_due: anything or at most 0 |
| 2026-01-31 | 2026-02-01 | True | days_past_due: must be 1 or must be 2 |
| 2026-01-31 | 2026-02-02 | True | days_past_due: must be 2 or must be 3 |
| 2026-01-31 | 2026-02-03 | True | days_past_due: must be 3 or must be 4 |
| 2026-01-31 | 2026-02-04 | True | days_past_due: must be 4 or must be 5 |
| 2026-01-31 | 2026-02-05 | True | days_past_due: must be 5 or must be 6 |
| 2026-01-31 | 2026-03-02 | True | days_past_due: must be 30 or must be 31 |
| 2026-01-31 | 2026-05-01 | True | days_past_due: must be 90 or must be 91 |

**The two encodings differ**

- Whether an outcome is a proven break: breaks every reading: A False, B True.
  - payment_due_date=2026-01-31, as_of_date=2026-01-30, account_past_due=False -> days_past_due=1
  - payment_due_date=2026-01-31, as_of_date=2026-01-31, account_past_due=False -> days_past_due=1
  - payment_due_date=2026-01-31, as_of_date=2026-02-01, account_past_due=False -> days_past_due=1

**Not covered by this rule**

- Late payment charges must also be computed from the payment due date in the statement, but there is no output for those charges or the day they were computed from.
- Late payment charges must also be computed from the payment due date, but the interface has no output for those charges.
- The computation is to be as specified under the Income Recognition, Asset Classification and Provisioning Directions, 2025, but the interface has no input for what they specify.
- The count is to be as specified under the Income Recognition, Asset Classification and Provisioning Directions, 2025, but there is no input for what those Directions specify.

## past-due-reporting

**Not approved.**

> Card-issuers shall report a credit card account as 'past due' to credit information companies (CICs) or levy penal charges, viz. late payment charges and other related charges, if any, only when a credit card account remains 'past due' for more than three days.
> (para 23)

> The number of 'days past due' and late payment charges shall, however, be computed from the payment due date mentioned in the credit card statement
> (para 23)

| Name | What it is |
| --- | --- |
| payment_due_date | Payment due date mentioned in the credit card statement. |
| as_of_date | Day on which the program decides about reporting. |
| account_past_due | Whether the account is past due on the as-of date. |
| reported_past_due (outcome) | Whether the program reported the account as past due to credit information companies on the as-of date. |

**Cases** ("or" marks readings that differ)

| payment_due_date | as_of_date | account_past_due | The rule allows |
| --- | --- | --- | --- |
| 2026-01-15 | 2026-01-14 | False | reported_past_due: must be False |
| 2026-01-15 | 2026-01-15 | True | reported_past_due: must be False |
| 2026-01-15 | 2026-01-18 | True | reported_past_due: anything or must be False |
| 2026-01-15 | 2026-01-19 | True | reported_past_due: anything |
| 2026-01-15 | 2026-01-20 | True | reported_past_due: anything |
| 2026-02-26 | 2026-03-01 | True | reported_past_due: anything or must be False |

**Not covered by this rule**

- Days past due are to be computed as specified in the RBI Income Recognition, Asset Classification and Provisioning Directions, 2025, whose method is not given in the interface or the sources.
- Days past due are to be computed as specified under the RBI (Commercial Banks - Income Recognition, Asset Classification and Provisioning) Directions, 2025, and the interface has no input for anything those Directions add.
- The account must have remained past due for more than three days, but there is no input for whether it was past due without a break since the payment due date.
- The number of 'days past due' must be computed from the payment due date in the statement, but there is no output for the number of days the program computed or reported.

## late-charge-levy

**Not approved.**

> Card-issuers shall report a credit card account as 'past due' to credit information companies (CICs) or levy penal charges, viz. late payment charges and other related charges, if any, only when a credit card account remains 'past due' for more than three days.
> (para 23)

> The number of 'days past due' and late payment charges shall, however, be computed from the payment due date mentioned in the credit card statement
> (para 23)

| Name | What it is |
| --- | --- |
| payment_due_date | Payment due date mentioned in the credit card statement. |
| as_of_date | Day on which the program decides about the charges. |
| account_past_due | Whether the account is past due on the as-of date. |
| late_charge_levied (outcome) | Whether the program levied late payment or other related charges on the as-of date. |

**Cases** ("or" marks readings that differ)

| payment_due_date | as_of_date | account_past_due | The rule allows |
| --- | --- | --- | --- |
| 2026-01-15 | 2026-01-14 | False | late_charge_levied: must be False |
| 2026-01-15 | 2026-01-15 | True | late_charge_levied: must be False |
| 2026-01-15 | 2026-01-18 | True | late_charge_levied: anything or must be False |
| 2026-01-15 | 2026-01-19 | True | late_charge_levied: anything |
| 2026-01-15 | 2026-01-20 | True | late_charge_levied: anything |
| 2026-02-26 | 2026-03-01 | True | late_charge_levied: anything or must be False |

**Not covered by this rule**

- Days past due are to be computed as specified in the RBI Income Recognition, Asset Classification and Provisioning Directions, 2025, whose method is not given in the interface or the sources.
- Days past due are to be computed as specified under the RBI (Commercial Banks - Income Recognition, Asset Classification and Provisioning) Directions, 2025, and the interface has no input for anything those Directions add.
- Late payment charges and the number of days past due must be computed from the payment due date in the statement, but there is no output for the day or number of days the program used.
- The account must have remained past due for more than three days, but there is no input for whether it was past due without a break since the payment due date.

## late-charge-start

**Not approved.**

> The number of 'days past due' and late payment charges shall, however, be computed from the payment due date mentioned in the credit card statement
> (para 23)

| Name | What it is |
| --- | --- |
| payment_due_date | Payment due date mentioned in the credit card statement. |
| late_charge_start_date (outcome) | Day from which the program computed the late payment charges. |

**Cases** ("or" marks readings that differ)

| payment_due_date | The rule allows |
| --- | --- |
| 2026-01-15 | late_charge_start_date: at least 2026-01-15 or at least 2026-01-16 |
| 2026-01-31 | late_charge_start_date: at least 2026-01-31 or at least 2026-02-01 |
| 2026-02-27 | late_charge_start_date: at least 2026-02-27 or at least 2026-02-28 |
| 2026-02-28 | late_charge_start_date: at least 2026-02-28 or at least 2026-03-01 |
| 2026-04-30 | late_charge_start_date: at least 2026-04-30 or at least 2026-05-01 |
| 2026-12-31 | late_charge_start_date: at least 2026-12-31 or at least 2027-01-01 |
| 2028-02-28 | late_charge_start_date: at least 2028-02-28 or at least 2028-02-29 |
| 2028-02-29 | late_charge_start_date: at least 2028-02-29 or at least 2028-03-01 |
| 2025-11-28 | late_charge_start_date: at least 2025-11-28 or at least 2025-11-29 |
| 2025-12-31 | late_charge_start_date: at least 2025-12-31 or at least 2026-01-01 |

**Not covered by this rule**

- Late payment charges are to be computed from the due date as specified under the RBI (Commercial Banks - Income Recognition, Asset Classification and Provisioning) Directions, 2025, and the interface has no input for anything those Directions add.
- The computation is to follow the RBI Income Recognition, Asset Classification and Provisioning Directions, 2025, whose method is not given in the interface or the sources.
- The number of 'days past due' must also be computed from the payment due date in the statement, but there is no output for it.

## late-charge-base

**Not approved.**

> issuers shall not capitalize i.e., levy interest or any other charges, on the unpaid taxes/levies/charges.
> (para 23)

> Late payment charges and other related charges shall be levied, only on the outstanding amount after the due date, and not on the total amount due.
> (para 23)

> late payment fee and other charges relating to delay in payment shall be levied only on the outstanding amount (adjusted for payments / refunds / reversed transactions as and when credited) after the payment due date and not on the total amount due.
> (para 23)

| Name | What it is |
| --- | --- |
| total_amount_due | Total amount due shown in the statement. |
| payments_credited | Payments towards that statement credited up to the day the charge is computed. |
| refunds_credited | Refunds credited to the account after the statement and up to the day the charge is computed. |
| reversals_credited | Reversed transactions credited after the statement and up to the day the charge is computed. |
| unpaid_taxes_levies_charges | Taxes, levies and charges included in the total amount due and still unpaid on the day the charge is computed. |
| late_charge_base (outcome) | Amount on which the program levied the late payment and related charges. |

**Cases** ("or" marks readings that differ)

| total_amount_due | payments_credited | refunds_credited | reversals_credited | unpaid_taxes_levies_charges | The rule allows |
| --- | --- | --- | --- | --- | --- |
| 10000 | 0 | 0 | 0 | 0 | late_charge_base: at most 10000 |
| 10000 | 0 | 0 | 0 | 0.01 | late_charge_base: at most 9999.99 |
| 10000 | 0 | 0 | 0 | 250 | late_charge_base: at most 9750 |
| 10000 | 0.01 | 0 | 0 | 0 | late_charge_base: at most 9999.99 |
| 10000 | 4000 | 0 | 0 | 0 | late_charge_base: at most 6000 |
| 10000 | 4000 | 0 | 0 | 250 | late_charge_base: at most 5750 |
| 10000 | 0 | 1500 | 0 | 0 | late_charge_base: at most 8500 |
| 10000 | 0 | 0 | 700 | 0 | late_charge_base: at most 9300 |
| 10000 | 4000 | 1500 | 700 | 0 | late_charge_base: at most 3800 |
| 10000 | 4000 | 1500 | 700 | 250 | late_charge_base: at most 3550 |

**Not covered by this rule**

- A refund or reversal above the cut-off for a transaction already paid for may be adjusted only with the cardholder's explicit consent (paragraph 31), but there is no input for the consent, the cut-off or whether the transaction was already paid for.
- Interest must not be levied on unpaid taxes, levies and charges either, but there is no output for interest in this rule.
- The base is the amount outstanding after the payment due date, but the interface has no input for the due date or for the day on which the charge is computed.
- The charges may be levied only on the amount outstanding after the payment due date, but there is no input for the due date or for the day the charge is computed.
- Under paragraph 31, a refund or reversal above the lower of one percent of the credit limit or Rs 5000, on a transaction already paid for, may be adjusted only with the cardholder's explicit consent, and the interface has no input for the credit limit, the consent or whether the transaction was already paid for.

## interest-base

**Not approved.**

> issuers shall not capitalize i.e., levy interest or any other charges, on the unpaid taxes/levies/charges.
> (para 23)

> Interest shall be levied only on the outstanding amount, adjusted for payments / refunds / reversed transactions.
> (para 23)

> In case a cardholder makes partial payment or does not clear the total amount due within the payment due date, interest free credit period will be lost, and interest may be levied from the date of transaction on the outstanding amount (adjusted for payments / refunds / reversed transactions as and when credited) and not on the total amount due.
> (para 23)

| Name | What it is |
| --- | --- |
| total_amount_due | Total amount due shown in the statement. |
| payments_credited | Payments towards that statement credited up to the day for which interest is computed. |
| refunds_credited | Refunds credited to the account after the statement and up to the day for which interest is computed. |
| reversals_credited | Reversed transactions credited after the statement and up to the day for which interest is computed. |
| unpaid_taxes_levies_charges | Taxes, levies and charges included in the total amount due and still unpaid on the day for which interest is computed. |
| interest_base (outcome) | Amount on which the program levied interest for that day. |

**Cases** ("or" marks readings that differ)

| total_amount_due | payments_credited | refunds_credited | reversals_credited | unpaid_taxes_levies_charges | The rule allows |
| --- | --- | --- | --- | --- | --- |
| 10000 | 0 | 0 | 0 | 0 | interest_base: at most 10000 |
| 10000 | 0 | 0 | 0 | 0.01 | interest_base: at most 9999.99 |
| 10000 | 0 | 0 | 0 | 250 | interest_base: at most 9750 |
| 10000 | 0.01 | 0 | 0 | 0 | interest_base: at most 9999.99 |
| 10000 | 4000 | 0 | 0 | 0 | interest_base: at most 6000 |
| 10000 | 4000 | 0 | 0 | 250 | interest_base: at most 5750 |
| 10000 | 0 | 1500 | 0 | 0 | interest_base: at most 8500 |
| 10000 | 0 | 0 | 700 | 0 | interest_base: at most 9300 |
| 10000 | 4000 | 1500 | 700 | 0 | interest_base: at most 3800 |
| 10000 | 4000 | 1500 | 700 | 250 | interest_base: at most 3550 |

**Not covered by this rule**

- A refund or reversal above the cut-off for a transaction already paid for may be adjusted only with the cardholder's explicit consent (paragraph 31), but there is no input for the consent, the cut-off or whether the transaction was already paid for.
- Charges other than interest must not be levied on unpaid taxes, levies and charges either, but there is no output for other charges in this rule.
- Interest may be levied from the date of transaction, but there is no input for that date and no output for the day interest starts.
- Interest may be levied only if the total amount due was not cleared within the payment due date, but there is no input for the due date or for what was paid by then.
- Under paragraph 31, a refund or reversal above the lower of one percent of the credit limit or Rs 5000, on a transaction already paid for, may be adjusted only with the cardholder's explicit consent, and the interface has no input for the credit limit, the consent or whether the transaction was already paid for.

## interest-start

**Not approved.**

> In case a cardholder makes partial payment or does not clear the total amount due within the payment due date, interest free credit period will be lost, and interest may be levied from the date of transaction on the outstanding amount (adjusted for payments / refunds / reversed transactions as and when credited) and not on the total amount due.
> (para 23)

| Name | What it is |
| --- | --- |
| transaction_date | Day of the transaction. |
| payment_due_date | Payment due date of the statement that includes the transaction. |
| total_amount_due | Total amount due shown in that statement. |
| payments_by_due_date | Payments towards that statement credited up to the payment due date. |
| refunds_by_due_date | Refunds credited after the statement and up to the payment due date. |
| reversals_by_due_date | Reversed transactions credited after the statement and up to the payment due date. |
| previous_bill_balance | Balance of the previous month's bill still outstanding. |
| interest_levied (outcome) | Whether the program levied interest on the transaction. |
| interest_start_date (outcome) | Day from which the program levied interest on the transaction; empty if it levied none. |

**Cases** ("or" marks readings that differ)

| transaction_date | payment_due_date | total_amount_due | payments_by_due_date | refunds_by_due_date | reversals_by_due_date | previous_bill_balance | The rule allows |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-01-10 | 2026-02-19 | 10000 | 0 | 0 | 0 | 0 | interest_levied: anything; interest_start_date: empty or >= 2026-01-10 |
| 2026-01-10 | 2026-02-19 | 10000 | 500 | 0 | 0 | 0 | interest_levied: anything; interest_start_date: empty or >= 2026-01-10 |
| 2026-01-10 | 2026-02-19 | 10000 | 10000 | 0 | 0 | 0 | interest_levied: must be False; interest_start_date: must be None |
| 2026-01-10 | 2026-02-19 | 10000 | 10000.01 | 0 | 0 | 0 | interest_levied: must be False; interest_start_date: must be None |
| 2026-01-10 | 2026-02-19 | 10000 | 10000 | 0 | 0 | 0.01 | interest_levied: anything or must be False; interest_start_date: empty or >= 2026-01-10 or must be None |
| 2026-01-10 | 2026-02-19 | 10000 | 10000 | 0 | 0 | 2000 | interest_levied: anything or must be False; interest_start_date: empty or >= 2026-01-10 or must be None |
| 2026-01-30 | 2026-02-19 | 10000 | 0 | 0 | 0 | 0 | interest_levied: anything; interest_start_date: empty or >= 2026-01-30 |
| 2026-01-30 | 2026-02-19 | 10000 | 500 | 0 | 0 | 0 | interest_levied: anything; interest_start_date: empty or >= 2026-01-30 |
| 2026-01-30 | 2026-02-19 | 10000 | 10000 | 0 | 0 | 0.01 | interest_levied: anything or must be False; interest_start_date: empty or >= 2026-01-30 or must be None |
| 2026-01-30 | 2026-02-19 | 10000 | 10000 | 0 | 0 | 2000 | interest_levied: anything or must be False; interest_start_date: empty or >= 2026-01-30 or must be None |

**Not covered by this rule**

- A refund or reversal above the cut-off for a transaction already paid for may be adjusted only with the cardholder's explicit consent (paragraph 31), but there is no input for the consent, the cut-off or whether the transaction was already paid for.
- Interest may be levied only on the outstanding amount, adjusted for payments, refunds and reversed transactions as and when credited, and not on the total amount due, but there is no output for the amount on which interest was levied.
- The clause concerns the loss of an interest-free credit period, but there is no input for whether the transaction had one.
- Under paragraph 30, a refund or reversal credited before the due date must be adjusted immediately against the payment due and notified to the cardholder, and the interface has no output for the adjustment or the notification.
- Under paragraph 31, a refund or reversal above the lower of one percent of the credit limit or Rs 5000, on a transaction already paid for, may be adjusted only with the cardholder's explicit consent, and the interface has no input for the credit limit, the consent or whether the transaction was already paid for.

## charge-change-effect

**Not approved.**

> Changes in charges shall be made only with prospective effect giving prior notice of at least one month.
> (para 23)

| Name | What it is |
| --- | --- |
| notice_date | Day the cardholder was given notice of the change in charges. |
| effective_date (outcome) | Day from which the program applied the changed charges. |

**Cases** ("or" marks readings that differ)

| notice_date | The rule allows |
| --- | --- |
| 2026-01-01 | effective_date: at least 2026-01-31 or at least 2026-02-01 or at least 2026-02-02 |
| 2026-01-15 | effective_date: at least 2026-02-14 or at least 2026-02-15 or at least 2026-02-16 |
| 2026-01-28 | effective_date: at least 2026-02-27 or at least 2026-02-28 or at least 2026-03-01 |
| 2026-01-29 | effective_date: at least 2026-02-28 or at least 2026-03-01 |
| 2026-01-30 | effective_date: at least 2026-02-28 or at least 2026-03-01 |
| 2026-01-31 | effective_date: at least 2026-02-28 or at least 2026-03-01 or at least 2026-03-02 |
| 2026-02-01 | effective_date: at least 2026-03-01 or at least 2026-03-02 or at least 2026-03-03 |
| 2026-02-28 | effective_date: at least 2026-03-28 or at least 2026-03-29 or at least 2026-03-30 |
| 2026-03-31 | effective_date: at least 2026-04-30 or at least 2026-05-01 |
| 2026-04-15 | effective_date: at least 2026-05-15 or at least 2026-05-16 |

**Not covered by this rule**

- Changes in charges must have prospective effect only, and the interface has no input or output showing whether the changed charges were applied to transactions or periods before the effective date.
- Changes in charges must have prospective effect only, but there is no input or output for whether the changed charges were applied to transactions, balances or periods before the effective date.

## charge-change-surrender

**Not approved.**

> If a cardholder desires to surrender his / her card on account of any change in charges to his / her disadvantage, he / she shall be permitted to do so without levying any extra charge for such closure, subject to payment of all dues by the cardholder.
> (para 23)

| Name | What it is |
| --- | --- |
| due_to_charge_change | Whether the cardholder asks to surrender the card on account of a change in charges. |
| change_disadvantageous | Whether the change in charges is to the cardholder's disadvantage. |
| outstanding_dues | Dues on the card account unpaid when the program decides on the surrender. |
| surrender_accepted (outcome) | Whether the program let the cardholder surrender the card. |
| closure_charge (outcome) | Extra charge the program levied for the closure. |

**Cases** ("or" marks readings that differ)

| due_to_charge_change | change_disadvantageous | outstanding_dues | The rule allows |
| --- | --- | --- | --- |
| True | True | 0 | surrender_accepted: must be True; closure_charge: at most 0 |
| True | True | 0.01 | surrender_accepted: anything; closure_charge: anything or at most 0 |
| True | True | 5000 | surrender_accepted: anything; closure_charge: anything or at most 0 |
| True | False | 0 | surrender_accepted: anything; closure_charge: anything |
| True | False | 0.01 | surrender_accepted: anything; closure_charge: anything |

**Not covered by this rule**

- Under paragraph 19, a closure request must be honoured within seven working days, not counting the days the cardholder takes to clear the dues, and the interface has no request date or closure date.
- Under paragraph 19, where dues are outstanding the card-issuer must give the cardholder details of them on receipt of the closure request, and the interface has no output for this.

## payment-window

**Not approved.**

> Card-issuers shall ensure that there is no delay in sending / dispatching / emailing bills / statements and the customer has sufficient number of days (at least one fortnight) for making payment before the interest starts getting charged.
> (para 24)

| Name | What it is |
| --- | --- |
| statement_sent_date | Day the bill or statement was sent, dispatched or emailed to the customer. |
| entity_fully_liable | Whether the card is a business credit card whose liability rests fully with the corporate or business entity. |
| agreed_due_date | Payment date that follows from an agreement between the card-issuer and the principal account holder; empty if there is none. |
| payment_due_date (outcome) | Last day the program gave the customer to pay before interest starts getting charged. |

**Cases** ("or" marks readings that differ)

| statement_sent_date | entity_fully_liable | agreed_due_date | The rule allows |
| --- | --- | --- | --- |
| 2026-01-05 | True | None | payment_due_date: at least 2026-01-18 or at least 2026-01-19 |
| 2026-01-05 | True | 2026-01-05 | payment_due_date: at least 2026-01-05 |
| 2026-01-05 | True | 2026-01-12 | payment_due_date: at least 2026-01-12 |
| 2026-01-05 | True | 2026-01-17 | payment_due_date: at least 2026-01-17 |
| 2026-01-05 | True | 2026-01-18 | payment_due_date: at least 2026-01-18 |
| 2026-01-05 | True | 2026-01-19 | payment_due_date: at least 2026-01-18 or at least 2026-01-19 |
| 2026-01-05 | True | 2026-01-20 | payment_due_date: at least 2026-01-18 or at least 2026-01-19 or at least 2026-01-20 |
| 2026-01-05 | True | 2026-02-04 | payment_due_date: at least 2026-01-18 or at least 2026-01-19 or at least 2026-02-04 |
| 2026-02-16 | True | None | payment_due_date: at least 2026-03-01 or at least 2026-03-02 |
| 2026-02-16 | True | 2026-02-16 | payment_due_date: at least 2026-02-16 |

**The two encodings differ**

- Whether an outcome breaks one of the readings: breaks some reading: A False, B True.
  - statement_sent_date=2026-01-05, entity_fully_liable=True, agreed_due_date=2026-01-20 -> payment_due_date=2026-01-19
  - statement_sent_date=2026-01-05, entity_fully_liable=True, agreed_due_date=2026-02-04 -> payment_due_date=2026-01-19
  - statement_sent_date=2026-01-05, entity_fully_liable=True, agreed_due_date=2026-02-04 -> payment_due_date=2026-01-20

**Not covered by this rule**

- Card-issuers must have a mechanism to ensure that the cardholder is in receipt of the billing statement, and the interface has no input or output for receipt.
- Interest must not start before the customer has had at least a fortnight to pay, but there is no output for the day interest actually started.
- The card-issuer must have a mechanism to ensure that the cardholder is in receipt of the billing statement, but there is no input for whether or when it was received.
- There must be no delay in sending, dispatching or emailing bills and statements, and the interface has no input for the day the statement was generated or was due to be sent.
- There must be no delay in sending, dispatching or emailing the bill or statement, but there is no input for the day it was generated or was due to be sent.
- Under paragraph 32, the timeframe for adjustment of refunds on business cards may also be as agreed with the principal account holder, and the interface has no input or output for that timeframe.

## bill-protest-response

**Not approved.**

> In case, a cardholder protests any bill, the card-issuer shall provide explanation and, wherever applicable, documentary evidence shall be provided to the cardholder within a maximum period of 30 days from the date of complaint.
> (para 25)

| Name | What it is |
| --- | --- |
| complaint_date | Day the cardholder complained about the bill. |
| evidence_applicable | Whether documentary evidence is applicable to the protested bill. |
| explanation_date (outcome) | Day the program provided an explanation to the cardholder; empty if it provided none. |
| evidence_date (outcome) | Day the program provided documentary evidence to the cardholder; empty if it provided none. |

**Cases** ("or" marks readings that differ)

| complaint_date | evidence_applicable | The rule allows |
| --- | --- | --- |
| 2026-01-01 | True | explanation_date: at most 2026-01-30 or at most 2026-01-31 or provided, on any day; evidence_date: at most 2026-01-30 or at most 2026-01-31 |
| 2026-01-01 | False | explanation_date: at most 2026-01-30 or at most 2026-01-31 or provided, on any day; evidence_date: anything |
| 2026-01-30 | True | explanation_date: at most 2026-02-28 or at most 2026-03-01 or provided, on any day; evidence_date: at most 2026-02-28 or at most 2026-03-01 |
| 2026-01-30 | False | explanation_date: at most 2026-02-28 or at most 2026-03-01 or provided, on any day; evidence_date: anything |
| 2026-01-31 | True | explanation_date: at most 2026-03-01 or at most 2026-03-02 or provided, on any day; evidence_date: at most 2026-03-01 or at most 2026-03-02 |
| 2026-01-31 | False | explanation_date: at most 2026-03-01 or at most 2026-03-02 or provided, on any day; evidence_date: anything |
| 2026-02-28 | True | explanation_date: at most 2026-03-29 or at most 2026-03-30 or provided, on any day; evidence_date: at most 2026-03-29 or at most 2026-03-30 |
| 2026-02-28 | False | explanation_date: at most 2026-03-29 or at most 2026-03-30 or provided, on any day; evidence_date: anything |
| 2026-04-15 | True | explanation_date: at most 2026-05-14 or at most 2026-05-15 or provided, on any day; evidence_date: at most 2026-05-14 or at most 2026-05-15 |
| 2026-04-15 | False | explanation_date: at most 2026-05-14 or at most 2026-05-15 or provided, on any day; evidence_date: anything |

**Not covered by this rule**

- Card-issuers must ensure that wrong bills are not raised and issued to cardholders, and the interface has no input or output for whether the bill was wrong.
- Card-issuers must ensure that wrong bills are not raised and issued, but there is no input or output for whether the bill was wrong.

## credit-consent-need

**Not approved.**

> Card-issuers shall seek explicit consent of the cardholder to adjust credit amount beyond a cut-off, one percent of the credit limit or ₹5000, whichever is lower, arising out of refund / failed / reversed transactions or similar transactions against the credit limit for which payment has already been made by the cardholder.
> (para 31)

| Name | What it is |
| --- | --- |
| credit_amount | Amount of the credit transaction. |
| credit_limit | Credit limit of the card. |
| credit_source | What the credit amount arose from. |
| payment_already_made | Whether the cardholder had already made payment for the transaction the credit relates to. |
| consent_sought (outcome) | Whether the program sought the cardholder's explicit consent to adjust the credit amount against the credit limit. |

**Cases** ("or" marks readings that differ)

| credit_amount | credit_limit | credit_source | payment_already_made | The rule allows |
| --- | --- | --- | --- | --- |
| 999.99 | 100000 | refund | True | consent_sought: anything |
| 1000 | 100000 | refund | True | consent_sought: anything |
| 1000.01 | 100000 | refund | True | consent_sought: must be True |
| 5000.00 | 499999 | refund | True | consent_sought: must be True |

**Not covered by this rule**

- A cardholder may ask for the credit to be reversed to their bank account whatever the cut-off, and no input says whether they did.
- Consent is required in order to adjust the credit against the credit limit, but no input says whether the card-issuer means to adjust it at all rather than send it to the bank account.
- Consent is required only to adjust the credit against the credit limit, and no input says whether the card-issuer means to adjust it or to pay it into the cardholder's bank account.

## credit-consent-collection

**Not approved.**

> The consent shall be obtained through e-mail or SMS within seven days of the credit transaction.
> (para 31)

| Name | What it is |
| --- | --- |
| credit_amount | Amount of the credit transaction. |
| credit_limit | Credit limit of the card. |
| credit_source | What the credit amount arose from. |
| payment_already_made | Whether the cardholder had already made payment for the transaction the credit relates to. |
| credit_date | Day of the credit transaction. |
| entity_fully_liable | Whether the card is a business credit card whose liability rests fully with the corporate or business entity. |
| agreed_adjustment_date | Last day for the adjustment of the refund under an agreement between the card-issuer and the principal account holder; empty if there is none. |
| consent_date (outcome) | Day the program obtained the cardholder's consent; empty if it obtained none. |
| consent_channel (outcome) | Channel through which the program obtained the consent; none if it obtained no consent. |

**Cases** ("or" marks readings that differ)

| credit_amount | credit_limit | credit_source | payment_already_made | credit_date | entity_fully_liable | agreed_adjustment_date | The rule allows |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 6000 | 200000 | refund | True | 2026-03-10 | False | 2026-03-17 | consent_date: empty or 2026-03-10 to 2026-03-16 or empty or 2026-03-10 to 2026-03-17 or empty or <= 2026-03-16 or empty or <= 2026-03-17 or empty, or from 2026-03-03 to 2026-03-17 or empty, or from 2026-03-04 to 2026-03-16 or empty, or from 2026-03-10 to 2026-03-16 or empty, or from 2026-03-10 to 2026-03-17; consent_channel: one of ['email', 'sms', 'none'] |
| 999.99 | 100000 | refund | True | 2026-03-10 | False | 2026-03-17 | consent_date: anything; consent_channel: anything |
| 1000 | 100000 | refund | True | 2026-03-10 | False | 2026-03-17 | consent_date: anything; consent_channel: anything |
| 1000.01 | 100000 | refund | True | 2026-03-10 | False | 2026-03-17 | consent_date: empty or 2026-03-10 to 2026-03-16 or empty or 2026-03-10 to 2026-03-17 or empty or <= 2026-03-16 or empty or <= 2026-03-17 or empty, or from 2026-03-03 to 2026-03-17 or empty, or from 2026-03-04 to 2026-03-16 or empty, or from 2026-03-10 to 2026-03-16 or empty, or from 2026-03-10 to 2026-03-17; consent_channel: one of ['email', 'sms', 'none'] |
| 6000 | 200000 | refund | True | 2026-03-10 | True | 2026-03-10 | consent_date: empty or 2026-03-10 to 2026-03-10 or empty or 2026-03-10 to 2026-03-16 or empty or 2026-03-10 to 2026-03-17 or empty or <= 2026-03-10 or empty or <= 2026-03-16 or empty or <= 2026-03-17 or empty, or from 2026-03-03 to 2026-03-10 or empty, or from 2026-03-03 to 2026-03-17 or empty, or from 2026-03-04 to 2026-03-10 or empty, or from 2026-03-04 to 2026-03-16 or empty, or from 2026-03-10 to 2026-03-10 or empty, or from 2026-03-10 to 2026-03-16 or empty, or from 2026-03-10 to 2026-03-17; consent_channel: one of ['email', 'sms', 'none'] |
| 6000 | 200000 | refund | True | 2026-03-10 | True | 2026-03-13 | consent_date: empty or 2026-03-10 to 2026-03-13 or empty or 2026-03-10 to 2026-03-16 or empty or 2026-03-10 to 2026-03-17 or empty or <= 2026-03-13 or empty or <= 2026-03-16 or empty or <= 2026-03-17 or empty, or from 2026-03-03 to 2026-03-13 or empty, or from 2026-03-03 to 2026-03-17 or empty, or from 2026-03-04 to 2026-03-13 or empty, or from 2026-03-04 to 2026-03-16 or empty, or from 2026-03-10 to 2026-03-13 or empty, or from 2026-03-10 to 2026-03-16 or empty, or from 2026-03-10 to 2026-03-17; consent_channel: one of ['email', 'sms', 'none'] |
| 6000 | 200000 | refund | True | 2026-03-10 | True | 2026-03-15 | consent_date: empty or 2026-03-10 to 2026-03-15 or empty or 2026-03-10 to 2026-03-16 or empty or 2026-03-10 to 2026-03-17 or empty or <= 2026-03-15 or empty or <= 2026-03-16 or empty or <= 2026-03-17 or empty, or from 2026-03-03 to 2026-03-15 or empty, or from 2026-03-03 to 2026-03-17 or empty, or from 2026-03-04 to 2026-03-15 or empty, or from 2026-03-04 to 2026-03-16 or empty, or from 2026-03-10 to 2026-03-15 or empty, or from 2026-03-10 to 2026-03-16 or empty, or from 2026-03-10 to 2026-03-17; consent_channel: one of ['email', 'sms', 'none'] |
| 6000 | 200000 | refund | True | 2026-03-10 | True | 2026-03-16 | consent_date: empty or 2026-03-10 to 2026-03-16 or empty or 2026-03-10 to 2026-03-17 or empty or <= 2026-03-16 or empty or <= 2026-03-17 or empty, or from 2026-03-03 to 2026-03-16 or empty, or from 2026-03-03 to 2026-03-17 or empty, or from 2026-03-04 to 2026-03-16 or empty, or from 2026-03-10 to 2026-03-16 or empty, or from 2026-03-10 to 2026-03-17; consent_channel: one of ['email', 'sms', 'none'] |
| 6000 | 200000 | refund | True | 2026-03-10 | True | 2026-03-17 | consent_date: empty or 2026-03-10 to 2026-03-16 or empty or 2026-03-10 to 2026-03-17 or empty or <= 2026-03-16 or empty or <= 2026-03-17 or empty, or from 2026-03-03 to 2026-03-17 or empty, or from 2026-03-04 to 2026-03-16 or empty, or from 2026-03-04 to 2026-03-17 or empty, or from 2026-03-10 to 2026-03-16 or empty, or from 2026-03-10 to 2026-03-17; consent_channel: one of ['email', 'sms', 'none'] |
| 6000 | 200000 | refund | True | 2026-03-10 | True | 2026-03-18 | consent_date: empty or 2026-03-10 to 2026-03-16 or empty or 2026-03-10 to 2026-03-17 or empty or 2026-03-10 to 2026-03-18 or empty or <= 2026-03-16 or empty or <= 2026-03-17 or empty or <= 2026-03-18 or empty, or from 2026-03-03 to 2026-03-17 or empty, or from 2026-03-03 to 2026-03-18 or empty, or from 2026-03-04 to 2026-03-16 or empty, or from 2026-03-04 to 2026-03-18 or empty, or from 2026-03-10 to 2026-03-16 or empty, or from 2026-03-10 to 2026-03-17 or empty, or from 2026-03-10 to 2026-03-18; consent_channel: one of ['email', 'sms', 'none'] |

**The two encodings differ**

- Whether an outcome is a proven break: breaks every reading: A False, B True.
  - credit_amount=6000, credit_limit=200000, credit_source=refund, payment_already_made=True, credit_date=2026-03-10, entity_fully_liable=False, agreed_adjustment_date=2026-03-17 -> consent_date=2026-03-02, consent_channel=email
  - credit_amount=6000, credit_limit=200000, credit_source=refund, payment_already_made=True, credit_date=2026-03-10, entity_fully_liable=False, agreed_adjustment_date=2026-03-17 -> consent_date=2026-03-02, consent_channel=sms
  - credit_amount=6000, credit_limit=200000, credit_source=refund, payment_already_made=True, credit_date=2026-03-10, entity_fully_liable=False, agreed_adjustment_date=2026-03-17 -> consent_date=2026-03-02, consent_channel=none

**Not covered by this rule**

- A cardholder may ask for the credit to be reversed to their bank account, and no input says whether they did.
- Consent is required in order to adjust the credit against the credit limit, but no input or output says whether the credit was adjusted.
- If no consent is received the credit must be reversed to the cardholder's bank account, and no output says what was done with the credit.
- The consent must be explicit, and no output says whether the consent obtained was explicit.
- The consent must be explicit, but no output says whether the consent obtained was explicit.

## credit-to-bank

**Not approved.**

> The card-issuers shall reverse the credit transaction to the cardholder’s bank account, if no consent / response is received from the cardholder.
> (para 31)

| Name | What it is |
| --- | --- |
| credit_amount | Amount of the credit transaction. |
| credit_limit | Credit limit of the card. |
| credit_source | What the credit amount arose from. |
| payment_already_made | Whether the cardholder had already made payment for the transaction the credit relates to. |
| credit_date | Day of the credit transaction. |
| cardholder_response | The cardholder's response, as of the as-of date, about adjusting the credit amount against the credit limit. |
| response_date | Day the cardholder's response was received; empty if there is none. |
| reversal_requested | Whether the cardholder has asked for the credit amount to be moved to the cardholder's bank account. |
| entity_fully_liable | Whether the card is a business credit card whose liability rests fully with the corporate or business entity. |
| agreed_adjustment_date | Last day for the adjustment of the refund under an agreement between the card-issuer and the principal account holder; empty if there is none. |
| as_of_date | Day on which the program decides what to do with the credit amount. |
| amount_to_bank (outcome) | Part of the credit amount the program moved to the cardholder's bank account; zero if it moved none. |

**Cases** ("or" marks readings that differ)

| credit_amount | credit_limit | credit_source | payment_already_made | credit_date | cardholder_response | response_date | reversal_requested | entity_fully_liable | agreed_adjustment_date | as_of_date | The rule allows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6000 | 200000 | refund | True | 2026-03-10 | consent_given | 2026-03-10 | False | False | 2026-03-17 | 2026-03-10 | amount_to_bank: anything |
| 6000 | 200000 | refund | True | 2026-03-10 | consent_given | 2026-03-10 | False | False | 2026-03-17 | 2026-03-17 | amount_to_bank: anything |
| 6000 | 200000 | refund | True | 2026-03-10 | consent_given | 2026-03-17 | False | False | 2026-03-17 | 2026-03-17 | amount_to_bank: anything or at least 4000.00 or at least 6000 |
| 6000 | 200000 | refund | True | 2026-03-10 | consent_given | 2026-03-17 | False | False | 2026-03-17 | 2026-03-18 | amount_to_bank: anything or at least 4000.00 or at least 6000 |
| 6000 | 200000 | refund | True | 2026-03-10 | consent_refused | 2026-03-10 | False | False | 2026-03-17 | 2026-03-18 | amount_to_bank: at least 4000.00 or at least 6000 |
| 6000 | 200000 | refund | True | 2026-03-10 | consent_refused | 2026-03-10 | False | False | 2026-03-17 | 2026-03-22 | amount_to_bank: at least 4000.00 or at least 6000 |
| 1000.01 | 100000 | refund | True | 2026-03-10 | no_response | None | False | False | None | 2026-03-30 | amount_to_bank: at least 0.01 or at least 1000.01 |
| 5000.01 | 600000 | refund | True | 2026-03-10 | no_response | None | False | False | None | 2026-03-30 | amount_to_bank: at least 0.01 or at least 5000.01 |
| 5000.01 | 500000 | refund | True | 2026-03-10 | no_response | None | False | False | None | 2026-03-30 | amount_to_bank: at least 0.01 or at least 5000.01 |
| 2000 | 100000 | refund | True | 2026-03-10 | no_response | None | True | False | None | 2026-03-30 | amount_to_bank: at least 1000.00 or at least 2000 |

**The two encodings differ**

- Whether an input can happen: A True, B False.
  - credit_amount=6000, credit_limit=200000, credit_source=refund, payment_already_made=True, credit_date=2026-03-10, cardholder_response=no_response, response_date=2026-03-10, reversal_requested=False, entity_fully_liable=False, agreed_adjustment_date=2026-03-17, as_of_date=2026-03-10
  - credit_amount=6000, credit_limit=200000, credit_source=refund, payment_already_made=True, credit_date=2026-03-10, cardholder_response=no_response, response_date=2026-03-10, reversal_requested=False, entity_fully_liable=False, agreed_adjustment_date=2026-03-17, as_of_date=2026-03-15
  - credit_amount=6000, credit_limit=200000, credit_source=refund, payment_already_made=True, credit_date=2026-03-10, cardholder_response=no_response, response_date=2026-03-10, reversal_requested=False, entity_fully_liable=False, agreed_adjustment_date=2026-03-17, as_of_date=2026-03-16
- Whether an outcome is a proven break: breaks every reading: A True, B False.
  - credit_amount=6000, credit_limit=200000, credit_source=refund, payment_already_made=True, credit_date=2026-03-10, cardholder_response=consent_refused, response_date=2026-03-10, reversal_requested=False, entity_fully_liable=False, agreed_adjustment_date=2026-03-17, as_of_date=2026-03-18 -> amount_to_bank=4000.00
  - credit_amount=6000, credit_limit=200000, credit_source=refund, payment_already_made=True, credit_date=2026-03-10, cardholder_response=consent_refused, response_date=2026-03-10, reversal_requested=False, entity_fully_liable=False, agreed_adjustment_date=2026-03-17, as_of_date=2026-03-18 -> amount_to_bank=4000.01
  - credit_amount=6000, credit_limit=200000, credit_source=refund, payment_already_made=True, credit_date=2026-03-10, cardholder_response=consent_refused, response_date=2026-03-10, reversal_requested=False, entity_fully_liable=False, agreed_adjustment_date=2026-03-17, as_of_date=2026-03-18 -> amount_to_bank=5999.99

**Not covered by this rule**

- A reversal the cardholder asks for must be made within three working days from receipt of the request, and no input gives the day the request was received.
- A reversal the cardholder requests must be made within three working days from receipt of the request, but no input gives the day the request was received.
- The consent must be explicit, and no input says whether the consent given was explicit.
- The consent must be explicit, but no input says whether the consent given was explicit.
- The consent must be obtained through e-mail or SMS, and no input gives the channel through which it was received.
- The consent must be obtained through e-mail or SMS, but no input gives the channel through which the consent was received.

## credit-reversal-request

**Not approved.**

> Notwithstanding the cut-off, if a cardholder makes a request to the card-issuer for reversal of the credit amount outstanding in the card account into his / her bank account, the card-issuer shall do it within three working days from the receipt of such request.
> (para 31)

| Name | What it is |
| --- | --- |
| request_made | Whether the cardholder asked the card-issuer to reverse the credit amount outstanding in the card account into their bank account. |
| credit_outstanding | Credit amount outstanding in the card account when the request was received. |
| liability_with_business | Whether the card is a business credit card on which the liability rests fully with the corporate or business entity. |
| timeframe_agreed | Whether the card-issuer and the principal account holder agreed a timeframe of their own for adjustment of refunds. |
| agreed_working_days | Length of that agreed timeframe, in working days; only meaningful if one was agreed. |
| amount_reversed (outcome) | Amount the program reversed into the cardholder's bank account; zero if none. |
| working_days_taken (outcome) | Working days from receipt of the request to the reversal, or to the day of looking if nothing has been reversed. |

**Cases** ("or" marks readings that differ)

| request_made | credit_outstanding | liability_with_business | timeframe_agreed | agreed_working_days | The rule allows |
| --- | --- | --- | --- | --- | --- |
| True | 0 | False | False | 0 | amount_reversed: anything; working_days_taken: anything |
| True | 0.01 | False | False | 0 | amount_reversed: 0 (not reversed yet) or >= 0.01 or 0 (still pending) or >= 0.01; working_days_taken: at most 2 or at most 3 |
| True | 1 | False | False | 0 | amount_reversed: 0 (not reversed yet) or >= 1 or 0 (still pending) or >= 1; working_days_taken: at most 2 or at most 3 |
| True | 2500 | False | False | 0 | amount_reversed: 0 (not reversed yet) or >= 2500 or 0 (still pending) or >= 2500; working_days_taken: at most 2 or at most 3 |
| True | 4999.99 | False | False | 0 | amount_reversed: 0 (not reversed yet) or >= 4999.99 or 0 (still pending) or >= 4999.99; working_days_taken: at most 2 or at most 3 |
| True | 5000 | False | False | 0 | amount_reversed: 0 (not reversed yet) or >= 5000 or 0 (still pending) or >= 5000; working_days_taken: at most 2 or at most 3 |
| True | 5000.01 | False | False | 0 | amount_reversed: 0 (not reversed yet) or >= 5000.01 or 0 (still pending) or >= 5000.01; working_days_taken: at most 2 or at most 3 |
| True | 80000 | False | False | 0 | amount_reversed: 0 (not reversed yet) or >= 80000 or 0 (still pending) or >= 80000; working_days_taken: at most 2 or at most 3 |
| False | 0 | False | False | 0 | amount_reversed: anything; working_days_taken: anything |
| True | 2500 | True | False | 0 | amount_reversed: 0 (not reversed yet) or >= 2500 or 0 (still pending) or >= 2500; working_days_taken: at most 2 or at most 3 |

**Not covered by this rule**

- The illustration describes the request as one for a refund of a transaction for which payment has already been made, but no input says what the outstanding credit arose from or whether that payment was made.
- The illustration speaks of a request for crediting a refund of a transaction for which payment has already been made, and no input says what the outstanding credit arose from or whether that transaction was paid.
- The request must be met notwithstanding the cut-off of one percent of the credit limit or Rs 5000, and no input gives the credit limit from which the cut-off is worked out.

## refund-in-bill

**Not approved.**

> As bill is yet to be generated in the given case, the refund amount received on October 19, 2023, shall be adjusted with other debits, prior to calculation of the Total Amount Due.
> (para 31)

| Name | What it is |
| --- | --- |
| purchase_date | Day of the transaction that the refund relates to. |
| refund_date | Day the credit from the refund, failed or reversed transaction was received in the card account. |
| refund_amount | Amount of that credit. |
| cycle_start_date | First day of the billing cycle that the bill covers. |
| bill_date | Day the bill for that billing cycle is generated. |
| net_debits | Net debits on the card account for the bill, including the original transaction if it falls in the cycle, without counting the refund in any way. |
| transaction_paid | Whether the cardholder had already paid for the original transaction when the refund was received. |
| liability_with_business | Whether the card is a business credit card on which the liability rests fully with the corporate or business entity. |
| timeframe_agreed | Whether the card-issuer and the principal account holder agreed a timeframe of their own for adjustment of refunds. |
| total_amount_due (outcome) | Total Amount Due the program calculates for the bill. |

**Cases** ("or" marks readings that differ)

| purchase_date | refund_date | refund_amount | cycle_start_date | bill_date | net_debits | transaction_paid | liability_with_business | timeframe_agreed | The rule allows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2023-10-15 | 2023-10-19 | 1200 | 2023-10-01 | 2023-10-30 | 5000 | False | False | False | total_amount_due: at most 3800 |
| 2023-10-15 | 2023-10-15 | 1200 | 2023-10-01 | 2023-10-30 | 5000 | False | False | False | total_amount_due: at most 3800 |
| 2023-10-15 | 2023-10-30 | 1200 | 2023-10-01 | 2023-10-30 | 5000 | False | False | False | total_amount_due: anything or at most 3800 |
| 2023-10-15 | 2023-10-31 | 1200 | 2023-10-01 | 2023-10-30 | 5000 | False | False | False | total_amount_due: anything |
| 2023-10-15 | 2023-11-04 | 1200 | 2023-10-01 | 2023-10-30 | 5000 | False | False | False | total_amount_due: anything |
| 2023-09-20 | 2023-10-19 | 1200 | 2023-10-01 | 2023-10-30 | 5000 | False | False | False | total_amount_due: anything or at most 3800 |
| 2023-10-15 | 2023-10-19 | 0.01 | 2023-10-01 | 2023-10-30 | 5000 | False | False | False | total_amount_due: at most 4999.99 |
| 2023-10-15 | 2023-10-19 | 4999.99 | 2023-10-01 | 2023-10-30 | 5000 | False | False | False | total_amount_due: at most 0.01 |
| 2023-10-15 | 2023-10-19 | 5000 | 2023-10-01 | 2023-10-30 | 5000 | False | False | False | total_amount_due: at most 0 |
| 2023-10-15 | 2023-10-19 | 5000.01 | 2023-10-01 | 2023-10-30 | 5000 | False | False | False | total_amount_due: at most -0.01 or at most 0 |

**The two encodings differ**

- Whether an outcome breaks one of the readings: breaks some reading: A True, B False.
  - purchase_date=2023-10-15, refund_date=2023-10-19, refund_amount=5000.01, cycle_start_date=2023-10-01, bill_date=2023-10-30, net_debits=5000, transaction_paid=False, liability_with_business=False, timeframe_agreed=False -> total_amount_due=0.00
  - purchase_date=2023-10-15, refund_date=2023-10-19, refund_amount=7000, cycle_start_date=2023-10-01, bill_date=2023-10-30, net_debits=5000, transaction_paid=False, liability_with_business=False, timeframe_agreed=False -> total_amount_due=0.00
  - purchase_date=2023-10-15, refund_date=2023-10-19, refund_amount=7000, cycle_start_date=2023-10-01, bill_date=2023-10-30, net_debits=5000, transaction_paid=False, liability_with_business=False, timeframe_agreed=False -> total_amount_due=-0.01
- Whether an outcome breaks one of the readings: breaks some reading: A False, B True.
  - purchase_date=2023-10-15, refund_date=2023-10-19, refund_amount=1200, cycle_start_date=2023-10-01, bill_date=2023-10-30, net_debits=5000, transaction_paid=True, liability_with_business=True, timeframe_agreed=False -> total_amount_due=3800.01
  - purchase_date=2023-10-15, refund_date=2023-10-19, refund_amount=1200, cycle_start_date=2023-10-01, bill_date=2023-10-30, net_debits=5000, transaction_paid=True, liability_with_business=True, timeframe_agreed=False -> total_amount_due=4999.99
  - purchase_date=2023-10-15, refund_date=2023-10-19, refund_amount=1200, cycle_start_date=2023-10-01, bill_date=2023-10-30, net_debits=5000, transaction_paid=True, liability_with_business=True, timeframe_agreed=False -> total_amount_due=5000.00

**Not covered by this rule**

- Adjusting a refund of a transaction already paid for needs the cardholder's explicit consent beyond the cut-off, and no input gives the consent or the credit limit.
- For business cards the timeframe for adjusting refunds may be as agreed with the principal account holder, but no input gives the length of the agreed timeframe.
- For business cards the timeframe for adjusting refunds may be as agreed, and no input gives the length or last day of the agreed timeframe.
- Paragraph 30 requires the adjustment to be notified to the cardholder, and no output says whether it was.
- Paragraph 30 requires the adjustment to be notified to the cardholder, but no output says whether it was.
- Scenario 1 concerns a refund within the same billing cycle, but no input gives the last day of the cycle where it differs from the day the bill is generated.
- The refund must be adjusted if the bill is yet to be generated, and no input says which came first when both fall on the same day.
- Where the transaction has already been paid for, adjusting a refund beyond the cut-off needs the cardholder's explicit consent, but no input gives that consent or the credit limit that sets the cut-off.

## refund-consent

**Not approved.**

> As the cardholder has already cleared the dues, card-issuers shall seek explicit consent of the cardholder to adjust the refund amount in line with the provision stipulated at paragraph 31 of the MD.
> (para 31)

| Name | What it is |
| --- | --- |
| credit_origin | What the credit amount in the card account arose from. |
| credit_amount | Amount of the credit. |
| credit_limit | Credit limit of the card. |
| transaction_paid | Whether the cardholder had already paid the dues for the original transaction when the credit arose. |
| bank_reversal_requested | Whether the cardholder asked for the credit to be paid into their bank account. |
| consent_sought (outcome) | Whether the program asked the cardholder for explicit consent to adjust the credit amount. |

**Cases** ("or" marks readings that differ)

| credit_origin | credit_amount | credit_limit | transaction_paid | bank_reversal_requested | The rule allows |
| --- | --- | --- | --- | --- | --- |
| refund | 999.99 | 100000 | True | False | consent_sought: anything or must be True |
| refund | 1000 | 100000 | True | False | consent_sought: anything or must be True |
| refund | 1000.01 | 100000 | True | False | consent_sought: must be True |
| refund | 5000.00 | 499999 | True | False | consent_sought: must be True |
| cardholder_overpayment | 6000 | 200000 | True | True | consent_sought: anything |
| cardholder_overpayment | 6000 | 200000 | True | False | consent_sought: anything |

**Not covered by this rule**

- Consent is required in order to adjust the refund, but no input says whether the card-issuer means to adjust it at all rather than send it to the bank account.
- Consent is required only to adjust the refund, and no input says whether the card-issuer means to adjust it or to pay it into the cardholder's bank account unasked.
- In line with paragraph 31 the consent must be obtained through e-mail or SMS within seven days of the credit transaction, but no input or output gives its channel or its day.
- Paragraph 31 requires the consent to be obtained through e-mail or SMS within seven days of the credit, and no output gives its channel or day.
- The refund must be adjusted if consent is given and credited to the bank account if it is not, and no input gives the cardholder's response and no output says what was done with the refund.

## default-reporting

**Not approved.**

> Before reporting default status of a credit cardholder to a Credit Information Company (CIC), the card-issuers shall ensure that they adhere to the procedure, approved by their Board, and intimate the cardholder prior to reporting of the status.
> (para 36)

> The disclosure / release of information, particularly about the default, shall be made only after the dispute is settled.
> (para 36)

| Name | What it is |
| --- | --- |
| procedure_board_approved | Whether the card-issuer's procedure for reporting default status is approved by its Board. |
| procedure_followed | Whether the steps of that procedure were followed for this cardholder. |
| cardholder_intimated | Whether the cardholder was intimated about the reporting of the default status. |
| intimation_date | Day the cardholder was intimated; only meaningful if they were. |
| dispute_raised | Whether there is or was a dispute on the card. |
| dispute_settled | Whether that dispute has been settled. |
| dispute_settlement_date | Day the dispute was settled; only meaningful if it was. |
| default_reported (outcome) | Whether the program released the cardholder's default status to a Credit Information Company. |
| report_date (outcome) | Day the program released it; only meaningful if it did. |

**Cases** ("or" marks readings that differ)

| procedure_board_approved | procedure_followed | cardholder_intimated | intimation_date | dispute_raised | dispute_settled | dispute_settlement_date | The rule allows |
| --- | --- | --- | --- | --- | --- | --- | --- |
| True | True | True | 2026-04-10 | False | False | 2026-04-20 | default_reported: anything; report_date: empty or >= 2026-04-10 or empty or >= 2026-04-11 or empty, or on or after 2026-04-10 or empty, or on or after 2026-04-11 |
| True | True | True | 2026-04-10 | True | False | 2026-04-20 | default_reported: must be False; report_date: anything |
| True | True | True | 2026-04-10 | True | True | 2026-04-20 | default_reported: anything; report_date: empty or >= 2026-04-20 or empty or >= 2026-04-21 or empty, or on or after 2026-04-20 or empty, or on or after 2026-04-21 |
| True | True | False | 2026-04-10 | False | False | 2026-04-20 | default_reported: must be False; report_date: anything |
| True | True | True | 2026-04-10 | True | True | 2026-03-31 | default_reported: anything; report_date: empty or >= 2026-04-10 or empty or >= 2026-04-11 or empty, or on or after 2026-04-10 or empty, or on or after 2026-04-11 |
| True | True | True | 2026-04-10 | True | True | 2026-04-11 | default_reported: anything; report_date: empty or >= 2026-04-11 or empty or >= 2026-04-12 or empty, or on or after 2026-04-11 or empty, or on or after 2026-04-12 |
| True | True | True | 2026-03-10 | False | False | 2026-03-10 | default_reported: anything; report_date: empty or >= 2026-03-10 or empty or >= 2026-03-11 or empty, or on or after 2026-03-10 or empty, or on or after 2026-03-11 |
| True | True | True | 2026-03-10 | True | True | 2026-02-08 | default_reported: anything; report_date: empty or >= 2026-03-10 or empty or >= 2026-03-11 or empty, or on or after 2026-03-10 or empty, or on or after 2026-03-11 |
| True | True | True | 2026-03-10 | True | True | 2026-03-11 | default_reported: anything; report_date: empty or >= 2026-03-11 or empty or >= 2026-03-12 or empty, or on or after 2026-03-11 or empty, or on or after 2026-03-12 |
| True | True | True | 2026-03-10 | True | True | 2026-04-09 | default_reported: anything; report_date: empty or >= 2026-04-09 or empty or >= 2026-04-10 or empty, or on or after 2026-04-09 or empty, or on or after 2026-04-10 |

**Not covered by this rule**

- Card-issuers must be particularly careful in the case of cards with pending disputes, but no input or output shows what care was taken.
- Card-issuers must be particularly careful with cards that have pending disputes, and no output shows that care.
- Information may be released only after a dispute is settled, but no input gives the day the dispute was raised, so a dispute raised only after the report cannot be told apart.
- Release must wait for the settlement of a dispute, and no input gives the day the dispute was raised, so a report made before the dispute arose cannot be told apart.
- The bar on disclosure before settlement covers information other than the default status, and no output says whether other information was released.
- The procedure must be made a part of the MITC, but no input says whether it was.
- The procedure must be well laid down and transparently followed, but no input says whether it was followed transparently.
- The procedure must be well laid down, transparently followed and made a part of the MITC, and no input says whether it was.

## default-status-update

**Not approved.**

> In the event the cardholder settles his / her dues after having been reported as defaulter, the card-issuer shall update the status with CIC within 30 days from the date of settlement.
> (para 36)

| Name | What it is |
| --- | --- |
| reported_as_defaulter | Whether the cardholder was reported to a Credit Information Company as a defaulter. |
| report_date | Day the cardholder was so reported; only meaningful if they were. |
| dues_settled | Whether the cardholder has settled their dues. |
| settlement_date | Day the dues were settled; only meaningful if they were. |
| as_of_date | Day on which the state of the record is looked at. |
| status_updated (outcome) | Whether the program had updated the cardholder's status with the Credit Information Company by the day of looking. |
| status_update_date (outcome) | Day the program updated the status; only meaningful if it did. |

**Cases** ("or" marks readings that differ)

| reported_as_defaulter | report_date | dues_settled | settlement_date | as_of_date | The rule allows |
| --- | --- | --- | --- | --- | --- |
| True | 2026-03-01 | True | 2026-05-10 | 2026-05-10 | status_updated: anything; status_update_date: empty or <= 2026-06-08 or empty or <= 2026-06-09 or empty, or on or before 2026-06-08 or empty, or on or before 2026-06-09 |
| True | 2026-03-01 | True | 2026-05-10 | 2026-05-11 | status_updated: anything; status_update_date: empty or <= 2026-06-08 or empty or <= 2026-06-09 or empty, or on or before 2026-06-08 or empty, or on or before 2026-06-09 |
| True | 2026-03-01 | True | 2026-05-10 | 2026-06-09 | status_updated: anything or must be True; status_update_date: empty or <= 2026-06-08 or empty or <= 2026-06-09 or empty, or on or before 2026-06-08 or empty, or on or before 2026-06-09 |
| True | 2026-03-01 | True | 2026-05-10 | 2026-06-10 | status_updated: must be True; status_update_date: empty or <= 2026-06-08 or empty or <= 2026-06-09 or empty, or on or before 2026-06-08 or empty, or on or before 2026-06-09 |
| True | 2026-03-01 | True | 2026-05-10 | 2026-06-11 | status_updated: must be True; status_update_date: empty or <= 2026-06-08 or empty or <= 2026-06-09 or empty, or on or before 2026-06-08 or empty, or on or before 2026-06-09 |
| True | 2026-05-11 | True | 2026-05-10 | 2026-06-10 | status_updated: anything; status_update_date: anything |
| True | 2026-05-10 | True | 2026-05-10 | 2026-06-10 | status_updated: anything or must be True; status_update_date: anything or empty or <= 2026-06-08 or empty or <= 2026-06-09 or empty, or on or before 2026-06-08 or empty, or on or before 2026-06-09 |
| False | 2026-03-01 | True | 2026-05-10 | 2026-06-10 | status_updated: anything; status_update_date: anything |
| True | 2026-03-01 | True | 2027-01-31 | 2027-03-01 | status_updated: anything; status_update_date: empty or <= 2027-03-01 or empty or <= 2027-03-02 or empty, or on or before 2027-03-01 or empty, or on or before 2027-03-02 |
| True | 2026-03-01 | True | 2027-01-31 | 2027-03-02 | status_updated: anything or must be True; status_update_date: empty or <= 2027-03-01 or empty or <= 2027-03-02 or empty, or on or before 2027-03-01 or empty, or on or before 2027-03-02 |

**Not covered by this rule**

- The status must be updated to reflect the settlement of the dues, but no output says what status was given to the Credit Information Company.
- The status must be updated to reflect the settlement, and no output says what status was recorded with the Credit Information Company.

## terms-change-notice

**Not approved.**

> The terms may be altered by the card-issuer, but 30 days’ notice of the change shall be given to the cardholder to enable him / her to withdraw if he / she so chooses.
> (para 79)

| Name | What it is |
| --- | --- |
| terms_altered | Whether the card-issuer alters the terms. |
| change_effective_date | Day the altered terms start to apply to the cardholder; only meaningful if the terms are altered. |
| notice_given (outcome) | Whether the program gave the cardholder notice of the change. |
| notice_date (outcome) | Day the program gave the notice; only meaningful if it did. |

**Cases** ("or" marks readings that differ)

| terms_altered | change_effective_date | The rule allows |
| --- | --- | --- |
| True | 2026-05-31 | notice_given: must be True; notice_date: empty or <= 2026-04-30 or empty or <= 2026-05-01 or on or before 2026-04-30 or on or before 2026-05-01 |
| True | 2026-07-01 | notice_given: must be True; notice_date: empty or <= 2026-05-31 or empty or <= 2026-06-01 or on or before 2026-05-31 or on or before 2026-06-01 |
| True | 2026-08-01 | notice_given: must be True; notice_date: empty or <= 2026-07-01 or empty or <= 2026-07-02 or on or before 2026-07-01 or on or before 2026-07-02 |
| True | 2027-03-01 | notice_given: must be True; notice_date: empty or <= 2027-01-29 or empty or <= 2027-01-30 or on or before 2027-01-29 or on or before 2027-01-30 |
| True | 2027-03-31 | notice_given: must be True; notice_date: empty or <= 2027-02-28 or empty or <= 2027-03-01 or on or before 2027-02-28 or on or before 2027-03-01 |
| True | 2028-03-01 | notice_given: must be True; notice_date: empty or <= 2028-01-30 or empty or <= 2028-01-31 or on or before 2028-01-30 or on or before 2028-01-31 |
| True | 2027-01-01 | notice_given: must be True; notice_date: empty or <= 2026-12-01 or empty or <= 2026-12-02 or on or before 2026-12-01 or on or before 2026-12-02 |
| True | 2027-01-31 | notice_given: must be True; notice_date: empty or <= 2026-12-31 or empty or <= 2027-01-01 or on or before 2026-12-31 or on or before 2027-01-01 |
| False | 2026-07-01 | notice_given: anything; notice_date: anything |
| True | 2026-01-31 | notice_given: must be True; notice_date: empty or <= 2025-12-31 or empty or <= 2026-01-01 or on or before 2025-12-31 or on or before 2026-01-01 |

**Not covered by this rule**

- The change must be notified through all the communication channels available, and no input or output gives the channels available or used.
- The change must be notified through all the communication channels available, but no input or output gives the channels available or used.
- The notice is to enable the cardholder to withdraw if they so choose, and no output says whether they were able to withdraw.
- The notice is to enable the cardholder to withdraw if they so choose, but no output says whether the cardholder was able to withdraw during the notice period.

## terms-deemed-acceptance

**Not approved.**

> After the notice period of 30 days, the cardholder would be deemed to have accepted the terms if he / she had not withdrawn during the specified period.
> (para 79)

| Name | What it is |
| --- | --- |
| notice_given | Whether the cardholder was given notice of the change in terms. |
| notice_date | Day the notice was given; only meaningful if it was. |
| withdrawn | Whether the cardholder has withdrawn. |
| withdrawal_date | Day the cardholder withdrew; only meaningful if they did. |
| as_of_date | Day for which the cardholder's acceptance is determined. |
| deemed_accepted (outcome) | Whether the program treats the cardholder as having accepted the changed terms on that day. |

**Cases** ("or" marks readings that differ)

| notice_given | notice_date | withdrawn | withdrawal_date | as_of_date | The rule allows |
| --- | --- | --- | --- | --- | --- |
| True | 2026-06-10 | False | 2026-06-15 | 2026-06-10 | deemed_accepted: must be False |
| True | 2026-06-10 | False | 2026-06-15 | 2026-06-11 | deemed_accepted: must be False |
| True | 2026-06-10 | False | 2026-06-15 | 2026-07-10 | deemed_accepted: anything or must be False or must be True |
| True | 2026-06-10 | False | 2026-06-15 | 2026-07-11 | deemed_accepted: anything or must be True |
| True | 2026-06-10 | False | 2026-06-15 | 2026-07-12 | deemed_accepted: anything or must be True |
| True | 2026-06-10 | True | 2026-07-10 | 2026-07-10 | deemed_accepted: anything or must be False or must be True |

**The two encodings differ**

- Whether an outcome breaks one of the readings: breaks some reading: A False, B True.
  - notice_given=True, notice_date=2026-06-10, withdrawn=False, withdrawal_date=2026-06-15, as_of_date=2026-07-10 -> deemed_accepted=False
  - notice_given=True, notice_date=2026-06-10, withdrawn=False, withdrawal_date=2026-06-15, as_of_date=2026-07-11 -> deemed_accepted=False
  - notice_given=True, notice_date=2026-06-10, withdrawn=False, withdrawal_date=2026-06-15, as_of_date=2026-07-12 -> deemed_accepted=False

**Not covered by this rule**

- The change must be notified through all the communication channels available, and no input says which channels were available or used for the notice.
- The change must be notified through all the communication channels available, but no input says through which channels the notice was given.
- The clause covers only acceptance deemed from silence, but no input says whether the cardholder expressly accepted the changed terms earlier.

## terms-change-channels

**Not approved.**

> The change in terms shall be notified to the cardholder through all the communication channels available.
> (para 79)

| Name | What it is |
| --- | --- |
| terms_altered | Whether the card-issuer alters the terms. |
| channels_available | Number of distinct communication channels available for reaching the cardholder. |
| channels_notified (outcome) | Number of those distinct channels through which the program notified the cardholder of the change. |

**Cases** ("or" marks readings that differ)

| terms_altered | channels_available | The rule allows |
| --- | --- | --- |
| True | 0 | channels_notified: at least 0 |
| True | 1 | channels_notified: at least 1 |
| True | 2 | channels_notified: at least 2 |
| True | 3 | channels_notified: at least 3 |
| True | 5 | channels_notified: at least 5 |
| False | 0 | channels_notified: anything |
| False | 1 | channels_notified: anything |

**Not covered by this rule**

- Paragraph 79 (context, outside clause 79#3) deems the cardholder to have accepted the terms after the 30-day notice period if they had not withdrawn during it, and the interface has no input or output for acceptance.
- Paragraph 79 (context, outside clause 79#3) gives the notice so that the cardholder can withdraw if they so choose, and the interface has no input or output for withdrawal.
- Paragraph 79 (context, outside clause 79#3) requires 30 days' notice of the change to be given to the cardholder, and the interface has no notice date or change date.
- The cardholder is deemed to have accepted the new terms only after the 30-day notice period and only if they had not withdrawn during it (paragraph 79, outside the listed clause), but there is no input or output for acceptance.
- The cardholder must be given 30 days' notice of the change (paragraph 79, outside the listed clause), but there is no input or output for when notice was given or when the change takes effect.
- The notice must enable the cardholder to withdraw if they so choose (paragraph 79, outside the listed clause), but there is no input or output for withdrawal.

## ombudsman-access

**Not approved.**

> For redressal of his / her grievance, the customer must first approach the concerned card-issuer.
> (para 85)

> If the card-issuer does not respond within a period of 30 days after filing of the complaint or rejects the complaint wholly / partly or if the customer is not satisfied with the response / resolution given by the card-issuer, the customer can lodge his / her a complaint with the Ombudsman, Reserve Bank
> (para 85)

| Name | What it is |
| --- | --- |
| issuer_approached | Whether the customer filed the complaint with the card-issuer. |
| complaint_date | Day the complaint was filed with the card-issuer; only meaningful if it was. |
| issuer_responded | Whether the card-issuer has responded to the complaint. |
| response_date | Day the card-issuer responded; only meaningful if it did. |
| issuer_decision | What the card-issuer has decided on the complaint. |
| customer_satisfied | Whether the customer is satisfied with the card-issuer's response or resolution; only meaningful if it responded. |
| as_of_date | Day the customer seeks to take the complaint to the Ombudsman, Reserve Bank. |
| ombudsman_open (outcome) | Whether the program tells or lets the customer lodge the complaint with the Ombudsman on that day. |

**Cases** ("or" marks readings that differ)

| issuer_approached | complaint_date | issuer_responded | response_date | issuer_decision | customer_satisfied | as_of_date | The rule allows |
| --- | --- | --- | --- | --- | --- | --- | --- |
| False | 2026-03-02 | False | 2026-03-02 | no_decision | False | 2026-03-02 | ombudsman_open: must be False |
| False | 2026-03-02 | False | 2026-03-02 | no_decision | False | 2026-04-01 | ombudsman_open: must be False |
| True | 2026-03-02 | False | 2026-03-02 | no_decision | False | 2026-03-02 | ombudsman_open: anything or must be False |
| True | 2026-03-02 | False | 2026-03-03 | no_decision | False | 2026-03-03 | ombudsman_open: anything or must be False |
| True | 2026-03-02 | False | 2026-04-01 | no_decision | False | 2026-04-01 | ombudsman_open: anything or must be False or must be True |
| True | 2026-03-02 | False | 2026-04-02 | no_decision | False | 2026-04-02 | ombudsman_open: must be True |
| True | 2026-03-02 | False | 2026-04-03 | no_decision | False | 2026-04-03 | ombudsman_open: must be True |
| True | 2026-02-10 | False | 2026-03-12 | no_decision | False | 2026-03-12 | ombudsman_open: anything or must be False or must be True |

**The two encodings differ**

- Whether an outcome is a proven break: breaks every reading: A True, B False.
  - issuer_approached=True, complaint_date=2026-03-02, issuer_responded=True, response_date=2026-03-07, issuer_decision=no_decision, customer_satisfied=False, as_of_date=2026-03-07 -> ombudsman_open=False
  - issuer_approached=True, complaint_date=2026-03-02, issuer_responded=True, response_date=2026-03-07, issuer_decision=no_decision, customer_satisfied=False, as_of_date=2026-03-31 -> ombudsman_open=False
  - issuer_approached=True, complaint_date=2026-03-02, issuer_responded=True, response_date=2026-03-07, issuer_decision=no_decision, customer_satisfied=False, as_of_date=2026-04-01 -> ombudsman_open=False
- Whether an outcome breaks one of the readings: breaks some reading: A False, B True.
  - issuer_approached=True, complaint_date=2026-03-02, issuer_responded=True, response_date=2026-03-07, issuer_decision=no_decision, customer_satisfied=False, as_of_date=2026-03-07 -> ombudsman_open=True
  - issuer_approached=True, complaint_date=2026-03-02, issuer_responded=True, response_date=2026-03-07, issuer_decision=no_decision, customer_satisfied=False, as_of_date=2026-03-31 -> ombudsman_open=True
  - issuer_approached=True, complaint_date=2026-03-02, issuer_responded=True, response_date=2026-03-07, issuer_decision=no_decision, customer_satisfied=False, as_of_date=2026-04-01 -> ombudsman_open=True

**Not covered by this rule**

- A physical complaint must be in the form specified in Annexure 'A' of the Reserve Bank - Integrated Ombudsman Scheme, 2021, but there is no input or output for the form used.
- Paragraph 85 (context, outside clauses 85#2 and 85#3) makes the card-issuer liable to compensate the complainant for loss of time, expenses, financial loss, harassment and mental anguish where the card-issuer is at fault and the grievance has not been redressed in time, and the interface has no input or output for fault or compensation.
- Paragraph 85 (context, outside clauses 85#2 and 85#3) says the complaint to the Ombudsman can be lodged online at https://cms.rbi.org.in or physically in the Annexure 'A' form sent to the Centralised Receipt and Processing Centre, Chandigarh, and the interface has no input or output for the method.
- The card-issuer is liable to compensate the complainant for loss of time, expenses, financial loss, harassment and mental anguish where it is at fault and the grievance was not redressed in time (paragraph 85, outside the listed clauses), but there is no input or output for fault, loss or compensation.
- The complaint to the Ombudsman is to be lodged by one of the listed methods, online at https://cms.rbi.org.in or by letter or post to the Centralised Receipt and Processing Centre in Chandigarh, but there is no input or output for the method or address.
