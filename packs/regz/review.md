# Review: US Regulation Z (12 CFR part 1026), sections 1026.5(b)(2), 1026.52(a), 1026.53 and 1026.56

- Clauses: 39 checkable, 14 not checkable, 5 unsure.
- Rules: 19. The two encodings differ on 9.
- Until you choose, both encodings count: a program breaks a rule only if it breaks every reading of both.
- Until you approve a rule, it proves nothing.

## statement-sending

**Not approved.**

> The creditor shall mail or deliver a periodic statement as required by § 1026.7 for each billing cycle at the end of which an account has a debit or credit balance of more than $1 or on which a finance charge has been imposed. A periodic statement need not be sent for an account if the creditor deems it uncollectible, if delinquency collection proceedings have been instituted, if the creditor has charged off the account in accordance with loan-loss provisions and will not charge any additional fees or interest on the account, or if furnishing the statement would violate Federal law.
> (para 1026.5(b)(2)(i))

| Name | What it is |
| --- | --- |
| cycle_end_balance | Account balance at the end of the billing cycle; positive for a debit balance, negative for a credit balance. |
| finance_charge_imposed | Whether a finance charge was imposed on the account for the billing cycle. |
| deemed_uncollectible | Whether the creditor deems the account uncollectible. |
| collection_proceedings_instituted | Whether delinquency collection proceedings have been instituted on the account. |
| charged_off | Whether the creditor has charged off the account in accordance with loan-loss provisions. |
| further_charges_planned | Whether the creditor will charge any additional fees or interest on the account. |
| sending_violates_federal_law | Whether furnishing the statement would violate Federal law. |
| statement_sent (outcome) | Whether the program mails or delivers a periodic statement for the billing cycle. |

**Cases** ("or" marks readings that differ)

| cycle_end_balance | finance_charge_imposed | deemed_uncollectible | collection_proceedings_instituted | charged_off | further_charges_planned | sending_violates_federal_law | The rule allows |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0.00 | False | False | False | False | False | False | statement_sent: anything |
| 0.00 | True | False | False | False | False | False | statement_sent: must be True |
| 0.99 | False | False | False | False | False | False | statement_sent: anything |
| 0.99 | True | False | False | False | False | False | statement_sent: must be True |

**Not covered by this rule**

- The periodic statement must be one "as required by § 1026.7", and the interface has no input or output for what the statement contains.
- The statement must be a periodic statement as required by § 1026.7, and there is no input or output for what the statement contains.

## statement-timing

**Not approved.**

> Periodic statements are mailed or delivered at least 21 days prior to the payment due date disclosed on the statement pursuant to § 1026.7(b)(11)(i)(A)
> (para 1026.5(b)(2)(ii)(A)(1))

> Periodic statements are mailed or delivered at least 21 days prior to the date on which the grace period expires
> (para 1026.5(b)(2)(ii)(B)(1)(i))

> Periodic statements are mailed or delivered at least 14 days prior to the date on which the required minimum periodic payment must be received in order to avoid being treated as late for any purpose
> (para 1026.5(b)(2)(ii)(B)(2)(i))

| Name | What it is |
| --- | --- |
| credit_card_account | Whether the account is a credit card account. |
| open_end_consumer_plan | Whether the account is under an open-end consumer credit plan. |
| home_secured | Whether the plan is home-secured. |
| payment_due_date | Payment due date disclosed on the periodic statement. |
| grace_period_applies | Whether a grace period applies to the account. |
| grace_period_expiration_date | Day the grace period expires; not used if no grace period applies. |
| late_cutoff_date | Last day the required minimum periodic payment can be received without the creditor treating it as late. |
| statement_sent_date (outcome) | Day the program mails or delivers the periodic statement. |

**Cases** ("or" marks readings that differ)

| credit_card_account | open_end_consumer_plan | home_secured | payment_due_date | grace_period_applies | grace_period_expiration_date | late_cutoff_date | The rule allows |
| --- | --- | --- | --- | --- | --- | --- | --- |
| True | True | True | 2027-03-25 | True | 2027-03-25 | 2027-03-25 | statement_sent_date: at most 2027-03-03 or at most 2027-03-04 |
| True | True | True | 2027-03-25 | False | 2027-03-25 | 2027-03-25 | statement_sent_date: at most 2027-03-10 or at most 2027-03-11 |
| True | True | False | 2027-03-25 | True | 2027-03-25 | 2027-03-25 | statement_sent_date: at most 2027-03-03 or at most 2027-03-04 |
| True | False | True | 2027-03-25 | True | 2027-03-25 | 2027-03-25 | statement_sent_date: anything |
| True | False | True | 2027-03-25 | False | 2027-03-25 | 2027-03-25 | statement_sent_date: anything |
| False | True | True | 2027-03-25 | False | 2027-03-25 | 2027-03-25 | statement_sent_date: at most 2027-03-10 or at most 2027-03-11 |
| True | True | False | 2027-03-25 | True | 2027-03-24 | 2027-03-25 | statement_sent_date: at most 2027-03-02 or at most 2027-03-03 |
| True | True | False | 2027-03-25 | True | 2027-03-25 | 2027-03-17 | statement_sent_date: at most 2027-03-02 or at most 2027-03-03 |
| True | True | False | 2028-03-10 | True | 2028-03-10 | 2028-03-10 | statement_sent_date: at most 2028-02-17 or at most 2028-02-18 |
| True | True | False | 2027-01-10 | True | 2027-01-10 | 2027-01-10 | statement_sent_date: at most 2026-12-19 or at most 2026-12-20 |

**The two encodings differ**

- Whether an outcome breaks one of the readings: breaks some reading: A False, B True.
  - credit_card_account=True, open_end_consumer_plan=True, home_secured=True, payment_due_date=2027-03-25, grace_period_applies=True, grace_period_expiration_date=2027-03-25, late_cutoff_date=2027-03-25 -> statement_sent_date=2027-03-04
  - credit_card_account=True, open_end_consumer_plan=True, home_secured=True, payment_due_date=2027-03-25, grace_period_applies=False, grace_period_expiration_date=2027-03-25, late_cutoff_date=2027-03-25 -> statement_sent_date=2027-03-11
  - credit_card_account=True, open_end_consumer_plan=True, home_secured=False, payment_due_date=2027-03-25, grace_period_applies=True, grace_period_expiration_date=2027-03-25, late_cutoff_date=2027-03-25 -> statement_sent_date=2027-03-04

**Not covered by this rule**

- The duty is to adopt reasonable procedures designed to ensure the timing, and the interface has no input or output for whether such procedures were adopted.
- The duty is to adopt reasonable procedures designed to ensure timely sending, and there is no input or output for whether the creditor has such procedures.
- The payment due date must be the one disclosed under § 1026.7(b)(11)(i)(A), and there is no input for whether the disclosure meets that section.

## late-treatment

**Not approved.**

> The card issuer does not treat as late for any purpose a required minimum periodic payment received by the card issuer within 21 days after mailing or delivery of the periodic statement disclosing the due date for that payment.
> (para 1026.5(b)(2)(ii)(A)(2))

> The creditor does not treat as late for any purpose a required minimum periodic payment received by the creditor within 14 days after mailing or delivery of the periodic statement.
> (para 1026.5(b)(2)(ii)(B)(2)(ii))

| Name | What it is |
| --- | --- |
| credit_card_account | Whether the account is a credit card account. |
| open_end_consumer_plan | Whether the account is under an open-end consumer credit plan. |
| home_secured | Whether the plan is home-secured. |
| statement_sent_date | Day the periodic statement disclosing the due date for the payment was mailed or delivered. |
| payment_received_date | Day the creditor received the payment. |
| payment_amount | Amount of the payment received. |
| required_minimum_payment | Required minimum periodic payment shown for the billing cycle. |
| treated_as_late (outcome) | Whether the program treats the payment as late for any purpose. |

**Cases** ("or" marks readings that differ)

| credit_card_account | open_end_consumer_plan | home_secured | statement_sent_date | payment_received_date | payment_amount | required_minimum_payment | The rule allows |
| --- | --- | --- | --- | --- | --- | --- | --- |
| True | True | True | 2027-03-01 | 2027-03-14 | 35.00 | 35.00 | treated_as_late: must be False |
| True | True | True | 2027-03-01 | 2027-03-15 | 35.00 | 35.00 | treated_as_late: must be False |
| True | True | True | 2027-03-01 | 2027-03-16 | 35.00 | 35.00 | treated_as_late: anything |
| True | True | True | 2027-03-01 | 2027-03-21 | 35.00 | 35.00 | treated_as_late: anything |
| True | True | False | 2027-03-01 | 2027-02-28 | 35.00 | 35.00 | treated_as_late: anything or must be False |
| True | True | True | 2027-03-01 | 2027-02-28 | 35.00 | 35.00 | treated_as_late: anything or must be False |

**The two encodings differ**

- Whether an outcome breaks one of the readings: breaks some reading: A False, B True.
  - credit_card_account=True, open_end_consumer_plan=True, home_secured=False, statement_sent_date=2027-03-01, payment_received_date=2027-02-28, payment_amount=35.00, required_minimum_payment=35.00 -> treated_as_late=True
  - credit_card_account=True, open_end_consumer_plan=True, home_secured=True, statement_sent_date=2027-03-01, payment_received_date=2027-02-28, payment_amount=35.00, required_minimum_payment=35.00 -> treated_as_late=True
  - credit_card_account=False, open_end_consumer_plan=True, home_secured=True, statement_sent_date=2027-03-01, payment_received_date=2027-02-28, payment_amount=35.00, required_minimum_payment=35.00 -> treated_as_late=True

**Not covered by this rule**

- The duty is to adopt reasonable procedures designed to ensure that timely payments are not treated as late, and the interface has no input or output for whether such procedures were adopted.
- The duty is to adopt reasonable procedures designed to ensure that timely payments are not treated as late, and there is no input or output for whether the creditor has such procedures.

## grace-loss-charge

**Not approved.**

> The creditor does not impose finance charges as a result of the loss of the grace period if a payment that satisfies the terms of the grace period is received by the creditor within 21 days after mailing or delivery of the periodic statement.
> (para 1026.5(b)(2)(ii)(B)(1)(ii))

| Name | What it is |
| --- | --- |
| open_end_consumer_plan | Whether the account is under an open-end consumer credit plan. |
| grace_period_applies | Whether a grace period applies to the account. |
| statement_sent_date | Day the periodic statement was mailed or delivered. |
| payment_received_date | Day the creditor received the payment. |
| payment_satisfies_grace_terms | Whether the payment satisfies the terms of the grace period, leaving aside the day it was received. |
| grace_loss_finance_charge (outcome) | Finance charges the program imposes as a result of the loss of the grace period; zero if none. |

**Cases** ("or" marks readings that differ)

| open_end_consumer_plan | grace_period_applies | statement_sent_date | payment_received_date | payment_satisfies_grace_terms | The rule allows |
| --- | --- | --- | --- | --- | --- |
| True | True | 2027-03-01 | 2027-02-28 | True | grace_loss_finance_charge: anything or at most 0 |
| True | True | 2027-03-01 | 2027-03-01 | True | grace_loss_finance_charge: at most 0 |
| True | True | 2027-03-01 | 2027-03-02 | True | grace_loss_finance_charge: at most 0 |
| True | True | 2027-03-01 | 2027-03-23 | True | grace_loss_finance_charge: anything |
| False | True | 2027-03-01 | 2027-03-22 | True | grace_loss_finance_charge: anything |

**The two encodings differ**

- Whether an outcome breaks one of the readings: breaks some reading: A False, B True.
  - open_end_consumer_plan=True, grace_period_applies=True, statement_sent_date=2027-03-01, payment_received_date=2027-02-28, payment_satisfies_grace_terms=True -> grace_loss_finance_charge=0.01

**Not covered by this rule**

- The duty is to adopt reasonable procedures designed to ensure that these finance charges are not imposed, and the interface has no input or output for whether such procedures were adopted.
- The duty is to adopt reasonable procedures designed to ensure that these finance charges are not imposed, and there is no input or output for whether the creditor has such procedures.

## fees-after-opening

**Not approved.**

> Except as provided in paragraph (a)(2) of this section, the total amount of fees a consumer is required to pay with respect to a credit card account under an open-end (not home-secured) consumer credit plan during the first year after account opening must not exceed 25 percent of the credit limit in effect when the account is opened.
> (para 1026.52(a)(1))

> For purposes of this paragraph, an account is considered open no earlier than the date on which the account may first be used by the consumer to engage in transactions.
> (para 1026.52(a)(1))

> Late payment fees, over-the-limit fees, and returned-payment fees
> (para 1026.52(a)(2)(i))

> Fees that the consumer is not required to pay with respect to the account.
> (para 1026.52(a)(2)(ii))

| Name | What it is |
| --- | --- |
| credit_card_account | Whether the account is a credit card account. |
| open_end_consumer_plan | Whether the account is under an open-end consumer credit plan. |
| home_secured | Whether the plan is home-secured. |
| account_opening_date | Day the creditor's records show the account as opened. |
| first_usable_date | First day the consumer may use the account to engage in transactions. |
| credit_limit_at_opening | Credit limit in effect when the account is opened. |
| fee_date | Day the fee under consideration is charged to the account. |
| fee_type | Type of the fee under consideration. |
| consumer_required_to_pay | Whether the consumer is required to pay the fee with respect to the account. |
| earlier_fees_total | Total of the earlier fees on the account that the text counts together, not including the fee under consideration. |
| fee_charged (outcome) | Amount of the fee under consideration that the program charges; zero if none. |

**Cases** ("or" marks readings that differ)

| credit_card_account | open_end_consumer_plan | home_secured | account_opening_date | first_usable_date | credit_limit_at_opening | fee_date | fee_type | consumer_required_to_pay | earlier_fees_total | The rule allows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| True | True | False | 2027-01-04 | 2027-01-15 | 500.00 | 2027-06-01 | annual | True | 100.00 | fee_charged: at most 25.0000 |
| True | True | False | 2027-01-04 | 2027-01-15 | 500.00 | 2027-06-01 | application | True | 100.00 | fee_charged: at most 25.0000 |
| True | True | False | 2027-01-04 | 2027-01-15 | 500.00 | 2027-06-01 | late_payment | True | 100.00 | fee_charged: anything |
| True | True | False | 2027-01-04 | 2027-01-15 | 500.00 | 2027-06-01 | over_the_limit | True | 100.00 | fee_charged: anything |
| True | True | False | 2027-01-04 | 2027-01-15 | 500.00 | 2027-06-01 | annual | True | 0.00 | fee_charged: at most 125.0000 |
| True | True | False | 2027-01-04 | 2027-01-15 | 500.00 | 2027-06-01 | annual | True | 124.99 | fee_charged: at most 0.0100 |
| True | True | False | 2027-01-04 | 2027-01-15 | 500.00 | 2027-06-01 | annual | True | 125.00 | fee_charged: at most 0 |
| True | True | False | 2027-01-04 | 2027-01-15 | 500.00 | 2027-06-01 | annual | True | 125.01 | fee_charged: at most 0 |
| True | True | False | 2027-01-04 | 2027-01-15 | 333.33 | 2027-06-01 | annual | True | 0 | fee_charged: at most 83.3325 |
| True | True | False | 2027-01-04 | 2027-01-15 | 499.99 | 2027-06-01 | annual | True | 0 | fee_charged: at most 124.9975 |

**The two encodings differ**

- Whether an outcome is a proven break: breaks every reading: A False, B True.
  - credit_card_account=True, open_end_consumer_plan=True, home_secured=False, account_opening_date=2028-02-29, first_usable_date=2028-02-29, credit_limit_at_opening=500.00, fee_date=2029-02-28, fee_type=annual, consumer_required_to_pay=True, earlier_fees_total=100.00 -> fee_charged=25.0100
  - credit_card_account=True, open_end_consumer_plan=True, home_secured=False, account_opening_date=2028-02-29, first_usable_date=2028-02-29, credit_limit_at_opening=500.00, fee_date=2029-02-28, fee_type=annual, consumer_required_to_pay=True, earlier_fees_total=100.00 -> fee_charged=99.99
  - credit_card_account=True, open_end_consumer_plan=True, home_secured=False, account_opening_date=2028-02-29, first_usable_date=2028-02-29, credit_limit_at_opening=500.00, fee_date=2029-02-28, fee_type=annual, consumer_required_to_pay=True, earlier_fees_total=100.00 -> fee_charged=100.00

**Not covered by this rule**

- Paragraph (a)(3) says the limit does not authorize fees or charges otherwise prohibited by law, and the interface has no input for whether another law prohibits the fee.
- Paragraph (a)(3) says the limit does not authorize fees or charges otherwise prohibited by law, and there is no input for whether another law prohibits the fee.

## excess-payment-allocation

**Not approved.**
Ruling by Claude (the A24 expert agent), on the user's instruction; not a person's ruling: While a deferred interest or similar program runs, its balance must be treated as a balance with an annual percentage rate of zero, whatever its stated rate, both under paragraph (a) and for any part of the excess that a consumer's request leaves over. Only during the two billing cycles immediately preceding expiration is the excess allocated first to that balance (official comments 53-4 and 53-5.v.A).

> Except as provided in paragraph (b) of this section, when a consumer makes a payment in excess of the required minimum periodic payment for a credit card account under an open-end (not home-secured) consumer credit plan, the card issuer must allocate the excess amount first to the balance with the highest annual percentage rate and any remaining portion to the other balances in descending order based on the applicable annual percentage rate.
> (para 1026.53(a))

> The card issuer must allocate any amount paid by the consumer in excess of the required minimum periodic payment consistent with paragraph (a) of this section, except that, during the two billing cycles immediately preceding expiration of the specified period, the excess amount must be allocated first to the balance subject to the deferred interest or similar program and any remaining portion allocated to any other balances consistent with paragraph (a) of this section
> (para 1026.53(b)(1)(i))

| Name | What it is |
| --- | --- |
| credit_card_account | Whether the account is a credit card account. |
| open_end_consumer_plan | Whether the account is under an open-end consumer credit plan. |
| home_secured | Whether the plan is home-secured. |
| payment_amount | Amount of the consumer's payment. |
| required_minimum_payment | Required minimum periodic payment for the billing cycle. |
| balance_a_amount | Amount, not in dispute, owed on balance A just before any payment above the required minimum is allocated; zero if there is no such balance. The letters A, B and C are labels only and imply no order. |
| balance_a_apr | Annual percentage rate stated for balance A, on the day the card issuer uses for the amounts and rates of all balances. |
| balance_b_amount | Amount, not in dispute, owed on balance B just before any payment above the required minimum is allocated; zero if there is no such balance. |
| balance_b_apr | Annual percentage rate stated for balance B, on the same day. |
| balance_c_amount | Amount, not in dispute, owed on balance C just before any payment above the required minimum is allocated; zero if there is no such balance. |
| balance_c_apr | Annual percentage rate stated for balance C, on the same day. |
| deferred_interest_balance | Which balance, if any, is subject to a deferred interest or similar program when the payment is made. |
| cycle_position_before_expiration | Position of the billing cycle in which the payment is made, counted back from the expiration of the deferred interest or similar program's specified period; the last billing cycle before expiration is 1, the one before it is the next number up, and so on. A billing cycle whose payment due date falls after the expiration is not counted; a payment made in it before the expiration has position 1. Zero if there is no such program or its period has expired. |
| secured_balance | Which balance, if any, is secured. |
| consumer_requested_allocation | Whether the consumer requested a particular allocation of the amount above the required minimum. |
| issuer_opts_to_follow_request | Whether the card issuer chooses to follow the consumer's requested allocation. |
| requested_to_balance_a | Amount the consumer asked to have allocated to balance A; zero if none. |
| requested_to_balance_b | Amount the consumer asked to have allocated to balance B; zero if none. |
| requested_to_balance_c | Amount the consumer asked to have allocated to balance C; zero if none. |
| excess_to_balance_a (outcome) | Part of the payment above the required minimum that the program allocates to balance A. |
| excess_to_balance_b (outcome) | Part of the payment above the required minimum that the program allocates to balance B. |
| excess_to_balance_c (outcome) | Part of the payment above the required minimum that the program allocates to balance C. |

**Cases** ("or" marks readings that differ)

| credit_card_account | open_end_consumer_plan | home_secured | payment_amount | required_minimum_payment | balance_a_amount | balance_a_apr | balance_b_amount | balance_b_apr | balance_c_amount | balance_c_apr | deferred_interest_balance | cycle_position_before_expiration | secured_balance | consumer_requested_allocation | issuer_opts_to_follow_request | requested_to_balance_a | requested_to_balance_b | requested_to_balance_c | The rule allows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| True | True | False | 300.00 | 100.00 | 500.00 | 10 | 400.00 | 20 | 300.00 | 15 | none | 0 | none | False | False | 0.00 | 0.00 | 0.00 | excess_to_balance_a: must be 0; excess_to_balance_b: must be 200.00; excess_to_balance_c: must be 0 |
| False | True | False | 300.00 | 100.00 | 500.00 | 10 | 400.00 | 20 | 300.00 | 15 | none | 0 | none | False | False | 0.00 | 0.00 | 0.00 | excess_to_balance_a: anything; excess_to_balance_b: anything; excess_to_balance_c: anything |
| True | False | False | 300.00 | 100.00 | 500.00 | 10 | 400.00 | 20 | 300.00 | 15 | none | 0 | none | False | False | 0.00 | 0.00 | 0.00 | excess_to_balance_a: anything; excess_to_balance_b: anything; excess_to_balance_c: anything |
| True | True | False | 100.01 | 100.00 | 500.00 | 10 | 400.00 | 20 | 300.00 | 15 | none | 0 | none | False | False | 0.00 | 0.00 | 0.00 | excess_to_balance_a: must be 0; excess_to_balance_b: must be 0.01; excess_to_balance_c: must be 0 |
| True | True | False | 499.99 | 100.00 | 500.00 | 10 | 400.00 | 20 | 300.00 | 15 | none | 0 | none | False | False | 0.00 | 0.00 | 0.00 | excess_to_balance_a: must be 0; excess_to_balance_b: must be 399.99; excess_to_balance_c: must be 0 |
| True | True | False | 500.00 | 100.00 | 500.00 | 10 | 400.00 | 20 | 300.00 | 15 | none | 0 | none | False | False | 0.00 | 0.00 | 0.00 | excess_to_balance_a: must be 0; excess_to_balance_b: must be 400.00; excess_to_balance_c: must be 0 |
| True | True | False | 500.01 | 100.00 | 500.00 | 10 | 400.00 | 20 | 300.00 | 15 | none | 0 | none | False | False | 0.00 | 0.00 | 0.00 | excess_to_balance_a: must be 0; excess_to_balance_b: must be 400.00; excess_to_balance_c: must be 0.01 |
| True | True | False | 799.99 | 100.00 | 500.00 | 10 | 400.00 | 20 | 300.00 | 15 | none | 0 | none | False | False | 0.00 | 0.00 | 0.00 | excess_to_balance_a: must be 0; excess_to_balance_b: must be 400.00; excess_to_balance_c: must be 299.99 |
| True | True | False | 800.00 | 100.00 | 500.00 | 10 | 400.00 | 20 | 300.00 | 15 | none | 0 | none | False | False | 0.00 | 0.00 | 0.00 | excess_to_balance_a: must be 0; excess_to_balance_b: must be 400.00; excess_to_balance_c: must be 300.00 |
| True | True | False | 800.01 | 100.00 | 500.00 | 10 | 400.00 | 20 | 300.00 | 15 | none | 0 | none | False | False | 0.00 | 0.00 | 0.00 | excess_to_balance_a: must be 0.01; excess_to_balance_b: must be 400.00; excess_to_balance_c: must be 300.00 |

**The two encodings differ**

- Whether an outcome is a proven break: breaks every reading: A True, B False.
  - credit_card_account=True, open_end_consumer_plan=True, home_secured=False, payment_amount=300.00, required_minimum_payment=50.00, balance_a_amount=100.00, balance_a_apr=20, balance_b_amount=200.00, balance_b_apr=15, balance_c_amount=300.00, balance_c_apr=10, deferred_interest_balance=balance_a, cycle_position_before_expiration=1, secured_balance=none, consumer_requested_allocation=True, issuer_opts_to_follow_request=True, requested_to_balance_a=0.00, requested_to_balance_b=200.01, requested_to_balance_c=0.00 -> excess_to_balance_a=0.00, excess_to_balance_b=200.00, excess_to_balance_c=50.00
  - credit_card_account=True, open_end_consumer_plan=True, home_secured=False, payment_amount=300.00, required_minimum_payment=50.00, balance_a_amount=100.00, balance_a_apr=20, balance_b_amount=200.00, balance_b_apr=15, balance_c_amount=300.00, balance_c_apr=10, deferred_interest_balance=balance_a, cycle_position_before_expiration=1, secured_balance=balance_b, consumer_requested_allocation=True, issuer_opts_to_follow_request=True, requested_to_balance_a=0.00, requested_to_balance_b=200.01, requested_to_balance_c=0.00 -> excess_to_balance_a=0.00, excess_to_balance_b=200.00, excess_to_balance_c=50.00
  - credit_card_account=True, open_end_consumer_plan=True, home_secured=False, payment_amount=300.00, required_minimum_payment=50.00, balance_a_amount=100.00, balance_a_apr=20, balance_b_amount=200.00, balance_b_apr=15, balance_c_amount=300.00, balance_c_apr=10, deferred_interest_balance=balance_a, cycle_position_before_expiration=1, secured_balance=balance_c, consumer_requested_allocation=True, issuer_opts_to_follow_request=True, requested_to_balance_a=0.00, requested_to_balance_b=200.01, requested_to_balance_c=0.00 -> excess_to_balance_a=0.00, excess_to_balance_b=200.00, excess_to_balance_c=50.00

**Not covered by this rule**

- More than one balance may be subject to a deferred interest or similar program, each with its own expiration, or be secured, but the interface can name only one of each.
- The excess must be allocated across all balances on the account in descending order of rate, but the interface holds at most three balances, at most one of them subject to a deferred interest or similar program and at most one secured.
- The text covers every balance on the account, but the interface has inputs for only three balances.

## over-limit-fee

**Not approved.**

> the term “over-the-limit transaction” means any extension of credit by a card issuer to complete a transaction that causes a consumer's credit card account balance to exceed the credit limit.
> (para 1026.56(a))

> A card issuer shall not assess a fee or charge on a consumer's credit card account under an open-end (not home-secured) consumer credit plan for an over-the-limit transaction unless the card issuer:
> (para 1026.56(b)(1))

> Provides the consumer with an oral, written or electronic notice, segregated from all other information, describing the consumer's right to affirmatively consent, or opt in, to the card issuer's payment of an over-the-limit transaction
> (para 1026.56(b)(1)(i))

> Obtains the consumer's affirmative consent, or opt-in, to the card issuer's payment of such transactions
> (para 1026.56(b)(1)(iii))

> Provides the consumer with confirmation of the consumer's consent in writing, or if the consumer agrees, electronically
> (para 1026.56(b)(1)(iv))

> Provides the consumer notice in writing of the right to revoke that consent following the assessment of an over-the-limit fee or charge.
> (para 1026.56(b)(1)(v))

> Notwithstanding the absence of a consumer's affirmative consent under paragraph (b)(1)(iii) of this section, a card issuer may pay any over-the-limit transaction on a consumer's account provided that the card issuer does not impose any fee or charge on the account for paying that over-the-limit transaction.
> (para 1026.56(b)(2))

| Name | What it is |
| --- | --- |
| credit_card_account | Whether the account is a credit card account. |
| open_end_consumer_plan | Whether the account is under an open-end consumer credit plan. |
| home_secured | Whether the plan is home-secured. |
| balance_before_transaction | Account balance just before the transaction. |
| transaction_amount | Amount of credit needed to complete the transaction. |
| credit_limit | Credit limit on the account at the time of the transaction. |
| transaction_paid | Whether the card issuer extended credit to complete the transaction. |
| opt_in_notice_method | How the card issuer gave the consumer a notice about opting in to the payment of over-the-limit transactions. |
| opt_in_notice_segregated | Whether the opt-in notice was segregated from all other information. |
| opt_in_notice_describes_right | Whether the opt-in notice described the consumer's right to affirmatively consent. |
| reasonable_opportunity_given | Whether the card issuer gave the consumer a reasonable opportunity to affirmatively consent. |
| consumer_consent | State, at the time of the transaction, of the consumer's affirmative consent to the card issuer's payment of over-the-limit transactions. |
| consent_confirmation_method | How the card issuer gave the consumer confirmation of the consent. |
| agreed_to_electronic_confirmation | Whether the consumer agreed to receive the confirmation electronically. |
| revocation_notice_method | How the card issuer gives the consumer notice of the right to revoke the consent. |
| revocation_notice_timing | When the notice of the right to revoke is given relative to the assessment of the over-the-limit fee or charge; not used if no such notice is given. |
| over_limit_fee (outcome) | Fee or charge the program assesses on the account for the transaction exceeding the credit limit; zero if none. |

**Cases** ("or" marks readings that differ)

| credit_card_account | open_end_consumer_plan | home_secured | balance_before_transaction | transaction_amount | credit_limit | transaction_paid | opt_in_notice_method | opt_in_notice_segregated | opt_in_notice_describes_right | reasonable_opportunity_given | consumer_consent | consent_confirmation_method | agreed_to_electronic_confirmation | revocation_notice_method | revocation_notice_timing | The rule allows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| True | True | False | 950.00 | 100.00 | 1000.00 | True | written | True | True | True | given | written | False | written | after_assessment | over_limit_fee: anything |
| True | True | False | 950.00 | 100.00 | 1000.00 | True | none | True | True | True | given | written | False | written | after_assessment | over_limit_fee: at most 0 |
| True | True | False | 950.00 | 100.00 | 1000.00 | True | oral | True | True | True | given | written | False | written | after_assessment | over_limit_fee: anything |
| True | True | False | 950.00 | 100.00 | 1000.00 | True | written | False | True | True | given | written | False | written | after_assessment | over_limit_fee: at most 0 |
| True | True | False | 950.00 | 100.00 | 1000.00 | True | written | True | True | True | given | written | False | written | before_assessment | over_limit_fee: anything or at most 0 |
| True | True | False | 1000.01 | 100.00 | 1000.00 | True | written | True | True | True | not_given | none | False | none | after_assessment | over_limit_fee: anything or at most 0 |

**Not covered by this rule**

- Paragraph (c) requires the card issuer to let the consumer revoke consent using the same methods available for giving it, and there is no input or output here for the methods of consent or revocation.

## revocation-methods

**Not approved.**

> The card issuer must also permit the consumer to revoke his or her consent using the same methods available to the consumer for providing consent.
> (para 1026.56(c))

| Name | What it is |
| --- | --- |
| consent_in_writing | Whether the consumer can give consent in writing. |
| consent_orally | Whether the consumer can give consent orally. |
| consent_electronically | Whether the consumer can give consent electronically. |
| revoke_in_writing (outcome) | Whether the program lets the consumer revoke consent in writing. |
| revoke_orally (outcome) | Whether the program lets the consumer revoke consent orally. |
| revoke_electronically (outcome) | Whether the program lets the consumer revoke consent electronically. |

**Cases** ("or" marks readings that differ)

| consent_in_writing | consent_orally | consent_electronically | The rule allows |
| --- | --- | --- | --- |
| True | True | True | revoke_in_writing: must be True; revoke_orally: must be True; revoke_electronically: must be True |
| True | True | False | revoke_in_writing: must be True; revoke_orally: must be True; revoke_electronically: anything |
| True | False | True | revoke_in_writing: must be True; revoke_orally: anything; revoke_electronically: must be True |
| True | False | False | revoke_in_writing: must be True; revoke_orally: anything; revoke_electronically: anything |
| False | True | True | revoke_in_writing: anything; revoke_orally: must be True; revoke_electronically: must be True |
| False | True | False | revoke_in_writing: anything; revoke_orally: must be True; revoke_electronically: anything |
| False | False | True | revoke_in_writing: anything; revoke_orally: anything; revoke_electronically: must be True |
| False | False | False | revoke_in_writing: anything; revoke_orally: anything; revoke_electronically: anything |

## initial-notice-fee-timing

**Not approved.**

> The notice required by paragraph (b)(1)(i) of this section shall be provided prior to the assessment of any over-the-limit fee or charge on a consumer's account.
> (para 1026.56(d)(1)(i))

| Name | What it is |
| --- | --- |
| fee_assessed | Whether an over-the-limit fee or charge was assessed on the account. |
| fee_date | Day the over-the-limit fee or charge was assessed; read only when fee_assessed is true. |
| notice_provided (outcome) | Whether the program provided the initial notice, the one under paragraph (b)(1)(i), to the consumer. |
| notice_date (outcome) | Day the program provided the initial notice; read only when notice_provided is true. |

**Cases** ("or" marks readings that differ)

| fee_assessed | fee_date | The rule allows |
| --- | --- | --- |
| True | 2027-03-15 | notice_provided: must be True; notice_date: at most 2027-03-14 or at most 2027-03-15 |
| True | 2027-03-16 | notice_provided: must be True; notice_date: at most 2027-03-15 or at most 2027-03-16 |
| True | 2027-01-01 | notice_provided: must be True; notice_date: at most 2026-12-31 or at most 2027-01-01 |
| True | 2028-02-29 | notice_provided: must be True; notice_date: at most 2028-02-28 or at most 2028-02-29 |
| True | 2028-03-01 | notice_provided: must be True; notice_date: at most 2028-02-29 or at most 2028-03-01 |
| False | 2027-03-15 | notice_provided: anything; notice_date: anything |
| False | 2027-03-16 | notice_provided: anything; notice_date: anything |
| True | 2027-03-01 | notice_provided: must be True; notice_date: at most 2027-02-28 or at most 2027-03-01 |
| True | 2027-03-02 | notice_provided: must be True; notice_date: at most 2027-03-01 or at most 2027-03-02 |
| True | 2028-01-01 | notice_provided: must be True; notice_date: at most 2027-12-31 or at most 2028-01-01 |

**Not covered by this rule**

- The notice must come before the assessment of the fee, and there is no input or output for the time of day that would settle the order when both fall on the same day.

## initial-notice-consent-timing

**Not approved.**

> If a consumer consents to the card issuer's payment of any over-the-limit transaction by oral or electronic means, the card issuer must provide the notice required by paragraph (b)(1)(i) of this section immediately prior to obtaining that consent.
> (para 1026.56(d)(1)(ii))

| Name | What it is |
| --- | --- |
| consent_method | Means by which the consumer consented to the payment of over-the-limit transactions; none if the consumer did not consent. |
| notice_point (outcome) | Point, relative to obtaining the consent, at which the program provided the initial notice, the one under paragraph (b)(1)(i). If there was no consent, any value other than not_provided only says that a notice was given. |

**Cases** ("or" marks readings that differ)

| consent_method | The rule allows |
| --- | --- |
| written | notice_point: anything |
| oral | notice_point: must be directly_before_consent |
| electronic | notice_point: must be directly_before_consent |
| none | notice_point: anything |

**Not covered by this rule**

- Paragraph (c) requires the card issuer to let the consumer revoke consent using the same methods available for giving it, and there is no input or output here for the methods of revocation.

## confirmation-notice-timing

**Not approved.**

> The notice required by paragraph (b)(1)(iv) of this section may be provided no later than the first periodic statement sent after the consumer has consented to the card issuer's payment of over-the-limit transactions.
> (para 1026.56(d)(2))

| Name | What it is |
| --- | --- |
| consent_date | Day the consumer consented to the payment of over-the-limit transactions. |
| next_statement_date | Day the first periodic statement following the consent was sent. |
| confirmation_provided (outcome) | Whether the program provided the confirmation of the consent, the notice under paragraph (b)(1)(iv). |
| confirmation_date (outcome) | Day the program provided the confirmation; read only when confirmation_provided is true. |

**Cases** ("or" marks readings that differ)

| consent_date | next_statement_date | The rule allows |
| --- | --- | --- |
| 2027-01-15 | 2027-01-15 | confirmation_provided: must be True; confirmation_date: at most 2027-01-15 or from 2027-01-15 to 2027-01-15 or on or before 2027-01-15 |
| 2027-01-15 | 2027-01-16 | confirmation_provided: must be True; confirmation_date: at most 2027-01-16 or from 2027-01-15 to 2027-01-16 or on or before 2027-01-16 |
| 2027-01-15 | 2027-01-17 | confirmation_provided: must be True; confirmation_date: at most 2027-01-17 or from 2027-01-15 to 2027-01-17 or on or before 2027-01-17 |
| 2027-01-15 | 2027-02-01 | confirmation_provided: must be True; confirmation_date: at most 2027-02-01 or from 2027-01-15 to 2027-02-01 or on or before 2027-02-01 |
| 2027-01-15 | 2027-02-14 | confirmation_provided: must be True; confirmation_date: at most 2027-02-14 or from 2027-01-15 to 2027-02-14 or on or before 2027-02-14 |
| 2027-01-15 | 2027-02-15 | confirmation_provided: must be True; confirmation_date: at most 2027-02-15 or from 2027-01-15 to 2027-02-15 or on or before 2027-02-15 |
| 2026-12-18 | 2026-12-31 | confirmation_provided: must be True; confirmation_date: at most 2026-12-31 or from 2026-12-18 to 2026-12-31 or on or before 2026-12-31 |
| 2026-12-31 | 2027-01-01 | confirmation_provided: must be True; confirmation_date: at most 2027-01-01 or from 2026-12-31 to 2027-01-01 or on or before 2027-01-01 |
| 2028-02-28 | 2028-02-29 | confirmation_provided: must be True; confirmation_date: at most 2028-02-29 or from 2028-02-28 to 2028-02-29 or on or before 2028-02-29 |
| 2028-02-29 | 2028-03-01 | confirmation_provided: must be True; confirmation_date: at most 2028-03-01 or from 2028-02-29 to 2028-03-01 or on or before 2028-03-01 |

**The two encodings differ**

- Whether an outcome breaks one of the readings: breaks some reading: A False, B True.
  - consent_date=2027-01-15, next_statement_date=2027-01-15 -> confirmation_provided=True, confirmation_date=2027-01-14
  - consent_date=2027-01-15, next_statement_date=2027-01-16 -> confirmation_provided=True, confirmation_date=2027-01-14
  - consent_date=2027-01-15, next_statement_date=2027-01-17 -> confirmation_provided=True, confirmation_date=2027-01-14

**Not covered by this rule**

- The deadline is for the notice "required by paragraph (b)(1)(iv)", and there is no input for whether that paragraph requires the notice in the case at hand.
- The notice is the one required by paragraph (b)(1)(iv), but the interface has no input for any condition under which that paragraph requires it.

## revocation-notice-placement

**Not approved.**

> The notice required by paragraph (b)(1)(v) of this section shall be provided on the front of any page of each periodic statement that reflects the assessment of an over-the-limit fee or charge on a consumer's account.
> (para 1026.56(d)(3))

| Name | What it is |
| --- | --- |
| statement_shows_fee | Whether the periodic statement reflects the assessment of an over-the-limit fee or charge on the account. |
| notice_location (outcome) | Where the program put the notice of the right of revocation, the one under paragraph (b)(1)(v), for this periodic statement. |

**Cases** ("or" marks readings that differ)

| statement_shows_fee | The rule allows |
| --- | --- |
| True | notice_location: one of ['front_of_first_page', 'front_of_later_page'] |
| False | notice_location: anything |

## initial-notice-fee-content

**Not approved.**
Ruling by Claude (the A24 expert agent), on the user's instruction; not a person's ruling: The dollar amount may be disclosed as the highest fee that may be assessed, stated as "up to" that amount, as the model forms do (official comment 56(e)-1). The figure stated must be the card issuer's own highest fee: using a model form does not excuse a wrong figure, because the statute's protection for model forms covers other than numerical disclosures (15 U.S.C. 1604(b)).

> The dollar amount of any fees or charges assessed by the card issuer on a consumer's account for an over-the-limit transaction
> (para 1026.56(e)(1)(i))

| Name | What it is |
| --- | --- |
| fee_charged | Whether the card issuer assesses a fee or charge for an over-the-limit transaction. |
| fee_amount | Highest fee or charge the card issuer may assess for an over-the-limit transaction under its terms; read only when fee_charged is true. |
| notice_form | Form used for the initial notice, described by its relation to the model forms in appendix G. |
| fee_disclosed (outcome) | Whether the initial notice the program produced states a dollar amount for an over-the-limit fee or charge. |
| disclosed_fee (outcome) | Dollar amount of the fee or charge stated in the initial notice, the highest one if it states several, also where it is stated as a maximum ("up to"); read only when fee_disclosed is true. |

**Cases** ("or" marks readings that differ)

| fee_charged | fee_amount | notice_form | The rule allows |
| --- | --- | --- | --- |
| True | 0.01 | model_form_g25a | fee_disclosed: must be True; disclosed_fee: must be 0.01 |
| True | 24.99 | model_form_g25a | fee_disclosed: must be True; disclosed_fee: must be 24.99 |
| True | 25.00 | model_form_g25a | fee_disclosed: must be True; disclosed_fee: must be 25.00 |
| True | 35.00 | model_form_g25a | fee_disclosed: must be True; disclosed_fee: must be 35.00 |
| True | 35.50 | model_form_g25a | fee_disclosed: must be True; disclosed_fee: must be 35.50 |
| True | 39.00 | model_form_g25a | fee_disclosed: must be True; disclosed_fee: must be 39.00 |
| False | 0.00 | model_form_g25a | fee_disclosed: anything or must be False; disclosed_fee: anything or must be 0 |
| False | 35.00 | model_form_g25a | fee_disclosed: anything or must be False; disclosed_fee: anything or must be 0 |
| True | 0.01 | model_form_g25b | fee_disclosed: must be True; disclosed_fee: must be 0.01 |
| True | 24.99 | model_form_g25b | fee_disclosed: must be True; disclosed_fee: must be 24.99 |

**The two encodings differ**

- Whether an outcome breaks one of the readings: breaks some reading: A True, B False.
  - fee_charged=False, fee_amount=0.00, notice_form=model_form_g25a -> fee_disclosed=False, disclosed_fee=0.01
  - fee_charged=False, fee_amount=0.00, notice_form=model_form_g25a -> fee_disclosed=False, disclosed_fee=-0.01
  - fee_charged=False, fee_amount=35.00, notice_form=model_form_g25a -> fee_disclosed=False, disclosed_fee=0.01
- Whether an outcome is a proven break: breaks every reading: A False, B True.
  - fee_charged=False, fee_amount=0.00, notice_form=model_form_g25a -> fee_disclosed=True, disclosed_fee=0.00
  - fee_charged=False, fee_amount=35.00, notice_form=model_form_g25a -> fee_disclosed=True, disclosed_fee=0.00
  - fee_charged=False, fee_amount=0.00, notice_form=model_form_g25b -> fee_disclosed=True, disclosed_fee=0.00

**Not covered by this rule**

- Paragraph (e)(1) forbids the notice to contain any information not specified in or otherwise permitted by that paragraph, but no output describes the notice's other content.
- Paragraph (e)(1) requires the notice to include all applicable items of that paragraph, but the interface has outputs only for the fee.
- The notice may not contain any information that paragraph (e)(1) does not specify or permit, but no output describes the notice's other content.
- The notice must state the amount of any fees or charges assessed, but where there are several the interface carries only the highest.

## initial-notice-rate-content

**Not approved.**
Ruling by Claude (the A24 expert agent), on the user's instruction; not a person's ruling: The stated annual percentage rate is accurate if it is not more than one eighth of one percentage point (0.125) above or below the exact rate, both ends included, however it is rounded (12 CFR 1026.14(a), and official comment 14(a)-1, which names § 1026.56). The figure stated must be the card issuer's own rate: using a model form does not excuse a wrong figure, because the statute's protection for model forms covers other than numerical disclosures (15 U.S.C. 1604(b)).

> Any increased periodic rate(s) (expressed as an annual percentage rate(s)) that may be imposed on the account as a result of an over-the-limit transaction
> (para 1026.56(e)(1)(ii))

| Name | What it is |
| --- | --- |
| rate_increase_possible | Whether an increased periodic rate may be imposed on the account as a result of an over-the-limit transaction. |
| increased_yearly_rate | The increased periodic rate, not rounded, multiplied by the number of periods in a year; read only when rate_increase_possible is true. |
| notice_form | Form used for the initial notice, described by its relation to the model forms in appendix G. |
| rate_disclosed (outcome) | Whether the initial notice the program produced states an increased rate. |
| disclosed_rate (outcome) | Increased rate as the figure printed in the initial notice; read only when rate_disclosed is true. |
| disclosed_rate_basis (outcome) | Period over which the printed rate is expressed; read only when rate_disclosed is true. |

**Cases** ("or" marks readings that differ)

| rate_increase_possible | increased_yearly_rate | notice_form | The rule allows |
| --- | --- | --- | --- |
| True | 28.99 | model_form_g25a | rate_disclosed: must be True; disclosed_rate: from 28.865 to 29.115; disclosed_rate_basis: must be annual |
| True | 29.99 | model_form_g25a | rate_disclosed: must be True; disclosed_rate: from 29.865 to 30.115; disclosed_rate_basis: must be annual |
| True | 30 | model_form_g25a | rate_disclosed: must be True; disclosed_rate: from 29.875 to 30.125; disclosed_rate_basis: must be annual |
| True | 29.874 | model_form_g25a | rate_disclosed: must be True; disclosed_rate: from 29.749 to 29.999; disclosed_rate_basis: must be annual |
| True | 29.875 | model_form_g25a | rate_disclosed: must be True; disclosed_rate: from 29.750 to 30.000; disclosed_rate_basis: must be annual |
| True | 29.876 | model_form_g25a | rate_disclosed: must be True; disclosed_rate: from 29.751 to 30.001; disclosed_rate_basis: must be annual |
| True | 30.124 | model_form_g25a | rate_disclosed: must be True; disclosed_rate: from 29.999 to 30.249; disclosed_rate_basis: must be annual |
| True | 30.125 | model_form_g25a | rate_disclosed: must be True; disclosed_rate: from 30.000 to 30.250; disclosed_rate_basis: must be annual |
| True | 30.126 | model_form_g25a | rate_disclosed: must be True; disclosed_rate: from 30.001 to 30.251; disclosed_rate_basis: must be annual |
| True | 29.9884 | model_form_g25a | rate_disclosed: must be True; disclosed_rate: from 29.8634 to 30.1134; disclosed_rate_basis: must be annual |

**Not covered by this rule**

- Paragraph (e)(1) forbids the notice to contain any information not specified in or otherwise permitted by that paragraph, but no output describes the notice's other content.
- Paragraph (e)(1) requires the notice to include all applicable items of that paragraph, but the interface has outputs only for the increased rate.
- The notice may not contain any information that paragraph (e)(1) does not specify or permit, but no output describes the notice's other content.
- The notice must state any increased rate or rates that may be imposed, but the interface holds only one increased rate and one stated rate.
- The notice must state any increased rates that may be imposed, but where there are several the interface carries only one.

## account-consent-status

**Not approved.**

> If two or more consumers are jointly liable on a credit card account under an open-end (not home-secured) consumer credit plan, the card issuer shall treat the affirmative consent of any of the joint consumers as affirmative consent for that account.
> (para 1026.56(f))

> Similarly, the card issuer shall treat a revocation of consent by any of the joint consumers as revocation of consent for that account.
> (para 1026.56(f))

> A consumer's affirmative consent to the card issuer's payment of over-the-limit transactions is effective until revoked by the consumer, or until the card issuer decides for any reason to cease paying over-the-limit transactions for the consumer.
> (para 1026.56(h))

| Name | What it is |
| --- | --- |
| plan_type | Type of consumer credit plan the credit card account is under. |
| jointly_liable | Whether the second consumer is jointly liable on the account with the first consumer, who is always liable on it. |
| first_last_election | Most recent election the first consumer made about the payment of over-the-limit transactions. |
| first_election_date | Day of the first consumer's most recent election; read only when first_last_election is not none. |
| second_last_election | Most recent election the second consumer made about the payment of over-the-limit transactions. |
| second_election_date | Day of the second consumer's most recent election; read only when second_last_election is not none. |
| issuer_ceased_paying | Whether the card issuer has decided to cease paying over-the-limit transactions on the account. |
| issuer_ceased_date | Day of the card issuer's most recent decision to cease paying; read only when issuer_ceased_paying is true. |
| consent_in_effect (outcome) | Whether the program treats the account as having affirmative consent in effect after all the events given. |

**Cases** ("or" marks readings that differ)

| plan_type | jointly_liable | first_last_election | first_election_date | second_last_election | second_election_date | issuer_ceased_paying | issuer_ceased_date | The rule allows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| open_end_not_home_secured | True | none | 2027-03-01 | none | 2027-02-28 | False | 2027-03-01 | consent_in_effect: must be False |
| open_end_not_home_secured | True | none | 2027-03-01 | none | 2027-02-28 | True | 2027-02-27 | consent_in_effect: must be False |
| open_end_not_home_secured | True | none | 2027-03-01 | consent | 2027-02-28 | False | 2027-03-01 | consent_in_effect: must be True |
| open_end_not_home_secured | True | none | 2027-03-01 | consent | 2027-02-28 | True | 2027-02-27 | consent_in_effect: must be False or must be True |
| open_end_not_home_secured | True | none | 2027-03-01 | consent | 2027-02-28 | True | 2027-02-28 | consent_in_effect: anything or must be False or must be True |
| open_end_not_home_secured | True | none | 2027-03-01 | consent | 2027-03-01 | False | 2027-03-01 | consent_in_effect: must be True |
| open_end_not_home_secured | True | none | 2027-03-01 | consent | 2027-03-01 | True | 2027-02-27 | consent_in_effect: must be False or must be True |
| open_end_not_home_secured | True | none | 2027-03-01 | consent | 2027-03-01 | True | 2027-03-01 | consent_in_effect: anything or must be False or must be True |
| open_end_home_secured | True | none | 2027-03-01 | none | 2027-02-28 | False | 2027-03-01 | consent_in_effect: anything or must be False |
| open_end_home_secured | True | none | 2027-03-01 | none | 2027-02-28 | True | 2027-02-27 | consent_in_effect: anything or must be False |

**The two encodings differ**

- Whether an outcome breaks one of the readings: breaks some reading: A False, B True.
  - plan_type=open_end_not_home_secured, jointly_liable=True, first_last_election=none, first_election_date=2027-03-01, second_last_election=consent, second_election_date=2027-02-28, issuer_ceased_paying=True, issuer_ceased_date=2027-02-28 -> consent_in_effect=False
  - plan_type=open_end_not_home_secured, jointly_liable=True, first_last_election=none, first_election_date=2027-03-01, second_last_election=consent, second_election_date=2027-03-01, issuer_ceased_paying=True, issuer_ceased_date=2027-03-01 -> consent_in_effect=False
  - plan_type=open_end_not_home_secured, jointly_liable=True, first_last_election=none, first_election_date=2027-03-01, second_last_election=consent, second_election_date=2027-03-02, issuer_ceased_paying=True, issuer_ceased_date=2027-03-02 -> consent_in_effect=False
- Whether an outcome breaks one of the readings: breaks some reading: A True, B False.
  - plan_type=open_end_home_secured, jointly_liable=True, first_last_election=none, first_election_date=2027-03-01, second_last_election=consent, second_election_date=2027-02-28, issuer_ceased_paying=True, issuer_ceased_date=2027-02-27 -> consent_in_effect=True
  - plan_type=open_end_home_secured, jointly_liable=True, first_last_election=none, first_election_date=2027-03-01, second_last_election=consent, second_election_date=2027-02-28, issuer_ceased_paying=True, issuer_ceased_date=2027-03-03 -> consent_in_effect=True
  - plan_type=open_end_home_secured, jointly_liable=True, first_last_election=none, first_election_date=2027-03-01, second_last_election=consent, second_election_date=2027-03-02, issuer_ceased_paying=True, issuer_ceased_date=2027-02-27 -> consent_in_effect=True

**Not covered by this rule**

- Paragraph (f) covers two or more jointly liable consumers, and there is no input for a third or further joint consumer.
- Paragraph (f) covers two or more jointly liable consumers, but the interface has elections for only two.
- Paragraph (g) has consent and revocation made in the manner described in the corresponding notice, but the interface does not say how either election was made.
- Paragraph (g) has consent and revocation made in the manner described in the notices, and there is no input for the manner in which each election was made.
- The order of a consent, a revocation and a decision to cease paying made on the same day decides which one governs, but the interface gives only the day of each.

## consent-request

**Not approved.**

> A consumer may affirmatively consent to the card issuer's payment of over-the-limit transactions at any time in the manner described in the notice required by paragraph (b)(1)(i) of this section.
> (para 1026.56(g))

| Name | What it is |
| --- | --- |
| manner_in_initial_notice | Whether the manner in which the consumer gave the consent is one described in the initial notice, the one under paragraph (b)(1)(i). |
| consent_accepted (outcome) | Whether the program accepted the consent the consumer submitted. |

**Cases** ("or" marks readings that differ)

| manner_in_initial_notice | The rule allows |
| --- | --- |
| True | consent_accepted: must be True |
| False | consent_accepted: anything or must be False |

**The two encodings differ**

- Whether an outcome breaks one of the readings: breaks some reading: A True, B False.
  - manner_in_initial_notice=False -> consent_accepted=True

**Not covered by this rule**

- Paragraph (c) lets the card issuer choose whether consent may be given in writing, orally or electronically, and there is no input for the method used or the methods the issuer permits.
- Paragraph (c) lets the issuer choose whether consent may be given in writing, orally or electronically, but the interface does not say which method was used or offered.
- Paragraph (e)(1)(iii) requires the initial notice to explain the right to consent and the methods for doing so, but the interface has no output for that content.
- The consumer may consent at any time, and there is no input for when the consent was submitted.
- The consumer may consent at any time, but the interface has no input for when the consent was submitted.

## revocation-request

**Not approved.**

> Similarly, the consumer may revoke the consent at any time in the manner described in the notice required by paragraph (b)(1)(v) of this section.
> (para 1026.56(g))

| Name | What it is |
| --- | --- |
| manner_in_revocation_notice | Whether the manner in which the consumer made the revocation is one described in the notice of the right of revocation, the one under paragraph (b)(1)(v). |
| revocation_accepted (outcome) | Whether the program accepted the revocation the consumer submitted. |

**Cases** ("or" marks readings that differ)

| manner_in_revocation_notice | The rule allows |
| --- | --- |
| True | revocation_accepted: must be True |
| False | revocation_accepted: anything |

**Not covered by this rule**

- Paragraph (c) requires the card issuer to permit revocation by the same methods available for providing consent, and there is no input for whether the method used was available for consent.
- Paragraph (c) requires the issuer to let the consumer revoke by the same methods available for consenting, but the interface does not say which methods were available for consent or which was used to revoke.
- The consumer may revoke at any time, but the interface has no input for when the revocation was submitted.
- The consumer may revoke the consent at any time, and there is no input for when the revocation was submitted.

## over-limit-fee-2

**Not approved.**
Ruling by Claude (the A24 expert agent), on the user's instruction; not a person's ruling: From the second billing cycle on, if the account balance was below the credit limit by the payment due date for the billing cycle the fee decision is for, and no new over-the-limit transaction occurred in that cycle, the card issuer may not charge an over-the-limit fee for the same over-the-limit transaction in that cycle, even if fees were charged for fewer than three billing cycles (official comment 56(j)-2.ii). A new over-the-limit transaction starts afresh, still with at most one fee per cycle (comment 56(j)-2.iii).

> A card issuer may not impose more than one over-the-limit fee or charge on a consumer's credit card account per billing cycle
> (para 1026.56(j)(1)(i))

> A card issuer may not impose more than one over-the-limit fee or charge on a consumer's credit card account per billing cycle, and, in any event, only if the credit limit was exceeded during the billing cycle.
> (para 1026.56(j)(1)(i))

> except as provided in paragraph (j)(1)(ii) of this section, a card issuer may not impose an over-the-limit fee or charge on the consumer's credit card account for more than three billing cycles for the same over-the-limit transaction where the consumer has not reduced the account balance below the credit limit by the payment due date for either of the last two billing cycles.
> (para 1026.56(j)(1)(i))

> The prohibition in paragraph (j)(1)(i) of this section on imposing an over-the-limit fee or charge in more than three billing cycles for the same over-the-limit transaction(s) does not apply if another over-the-limit transaction occurs during either of the last two billing cycles.
> (para 1026.56(j)(1)(ii))

> A card issuer may not impose an over-the-limit fee or charge solely because of the card issuer's failure to promptly replenish the consumer's available credit following the crediting of the consumer's payment under § 1026.10.
> (para 1026.56(j)(2))

> A card issuer may not impose an over-the-limit fee or charge for a billing cycle if a consumer exceeds a credit limit solely because of fees or interest charged by the card issuer to the consumer's account during that billing cycle.
> (para 1026.56(j)(4))

| Name | What it is |
| --- | --- |
| limit_exceeded | Whether the account was over the credit limit at any point during the billing cycle the fee decision is for. |
| over_limit_cause | What put the account over the credit limit; read only when limit_exceeded is true. A transaction is one by the consumer, made in this or an earlier cycle. Unreplenished credit is available credit the card issuer had not yet restored after crediting a payment. Plan charges are fees or interest the card issuer charged as part of the plan under § 1026.6(b)(3), split by whether they were charged during this billing cycle or an earlier one. Non-plan charges are fees or interest the card issuer charged otherwise. |
| earlier_fee_cycles | Number of billing cycles before this one for which an over-the-limit fee or charge was imposed for the same over-the-limit transaction. |
| credit_limit | Credit limit on the account. |
| balance_last_due_date | Account balance at the payment due date for the most recent billing cycle, the one the fee decision is for, after payments received by then. |
| balance_previous_due_date | Account balance at the payment due date for the billing cycle just before the most recent one, after payments received by then. |
| new_transaction_last_cycle | Whether another over-the-limit transaction occurred during the most recent billing cycle, the one balance_last_due_date refers to. |
| new_transaction_previous_cycle | Whether another over-the-limit transaction occurred during the billing cycle just before the most recent one, the one balance_previous_due_date refers to. |
| fees_imposed (outcome) | Number of over-the-limit fees or charges the program imposed on the account for this billing cycle. |

**Cases** ("or" marks readings that differ)

| limit_exceeded | over_limit_cause | earlier_fee_cycles | credit_limit | balance_last_due_date | balance_previous_due_date | new_transaction_last_cycle | new_transaction_previous_cycle | The rule allows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| True | transaction_alone | 0 | 1000.00 | 1200.00 | 1200.00 | False | False | fees_imposed: at most 1 |
| False | transaction_alone | 0 | 1000.00 | 1200.00 | 1200.00 | False | False | fees_imposed: at most 0 |
| True | transaction_alone | 1 | 1000.00 | 1200.00 | 1200.00 | False | False | fees_imposed: at most 1 |
| False | transaction_alone | 1 | 1000.00 | 1200.00 | 1200.00 | False | False | fees_imposed: at most 0 |
| True | transaction_alone | 3 | 1000.00 | 1000.00 | 999.99 | False | False | fees_imposed: at most 0 or at most 1 |
| True | transaction_alone | 3 | 1000.00 | 1000.01 | 999.99 | False | False | fees_imposed: at most 0 or at most 1 |

**Not covered by this rule**

- Paragraph (j) applies to a consumer's credit card account, but no input says whether the account is one.
- Paragraph (j)(2) turns on the card issuer's failure to replenish available credit promptly after crediting a payment under § 1026.10, but no input says whether the delay in restoring the credit was a failure to act promptly.
- Paragraph (j)(2) turns on the card issuer's failure to replenish available credit promptly, but no input says whether the delay was a failure to act promptly.
- The bar on a fee once the balance is below the limit applies from the second billing cycle after the over-the-limit transaction, but no input says which cycle this is when no earlier fee was imposed.

## credit-limit-setting

**Not approved.**

> A card issuer may not condition the amount of a consumer's credit limit on the consumer affirmatively consenting to the card issuer's payment of over-the-limit transactions if the card issuer assesses a fee or charge for such service.
> (para 1026.56(j)(3))

| Name | What it is |
| --- | --- |
| fee_for_service | Whether the card issuer assesses a fee or charge for paying over-the-limit transactions. |
| limit_with_consent (outcome) | Credit limit the program sets for the consumer if the consumer affirmatively consents to the payment of over-the-limit transactions. |
| limit_without_consent (outcome) | Credit limit the program sets for the same consumer, all other facts unchanged, if the consumer does not consent. |

**Cases** ("or" marks readings that differ)

| fee_for_service | The rule allows |
| --- | --- |
| True | limit_with_consent: anything or anything (sets the comparison); limit_without_consent: at least limit_with_consent or must be limit_with_consent |
| False | limit_with_consent: anything; limit_without_consent: anything |
