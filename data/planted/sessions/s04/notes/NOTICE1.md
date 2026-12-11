# NOTICE1

OK (new charge applies) when change_date - notice_date >= 30. With the transaction taken on the change
date (the binding's assumption), the 30-day reading is always met. The calendar-month reading can disagree
(e.g. notice 31 Jan, change 2 Mar = 30 days, still before 3 Mar), but one reading is enough.
A run with txn_date before change_date gave no finding: the binding replaces txn_date with change_date when judging.
