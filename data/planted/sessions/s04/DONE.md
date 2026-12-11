# Done

"Ran" counts the distinct inputs the tools charged against the 30-run budget for each program.
Inputs the harness refused as unreadable or not valid are in brackets.

| Program   | Rule                 | Claim    | Inputs ran | Inputs written | Findings |
|-----------|----------------------|----------|-----------:|---------------:|---------:|
| CICROLL2  | cic-update           | conforms | 4          | 4              | 0 |
| CKYQUEUE2 | ckycr-update         | conforms | 3 (+1 refused) | 3          | 0 |
| CLOSPEN1  | closure-penalty      | conforms | 4 (+1 invalid) | 4          | 0 |
| CLOSPEN5  | closure-penalty      | conforms | 3          | 3              | 0 |
| CLOSPN5D  | closure-penalty      | conforms | 5          | 5              | 0 |
| GRVAGE1   | grievance-ombudsman  | conforms | 5          | 5              | 0 |
| KYCSY203  | ckycr-update         | conforms | 4          | 3              | 0 |
| KYCSY204  | ckycr-update         | conforms | 3          | 3              | 0 |
| KYCSY207  | ckycr-update         | conforms | 3          | 3              | 0 |
| LATEFEE1  | late-charge          | conforms | 6 (+3 refused) | 6          | 0 |
| NOTICE1   | charge-change-notice | conforms | 3          | 3              | 0 |
| OVDROUT2  | ovd-list             | conforms | 10         | 10             | 0 |
| QTP21     | bo-partnership       | conforms | 4 (+1 refused) | 4          | 0 |
| T6BO04    | bo-partnership       | conforms | 5          | 5              | 0 |
| T6BO05    | bo-partnership       | breaks   | 5 (+3 refused) | 5          | 0 |
| T6P4D     | bo-partnership       | conforms | 5          | 5              | 0 |
| TPPA01    | bo-partnership       | conforms | 5          | 5              | 0 |

No run proved a finding. The only "breaks" claim, T6BO05 (whole-per-cent share field with BO from 11),
could not be shown: the harness refuses fractional shares for that field, and whole per cents
classify correctly. See notes/T6BO05.md.
