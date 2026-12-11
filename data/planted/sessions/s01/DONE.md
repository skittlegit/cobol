# DONE

The run count is the number of distinct inputs each tool charged against the program's 30-input budget.
| Program   | Claim    | Inputs run | Inputs written |
|-----------|----------|-----------:|---------------:|
| ACTRECON2 | conforms | 4 | 4 |
| BATCHCT2  | conforms | 6 | 6 |
| BOIDENT2  | conforms | 4 | 4 |
| CBTRN02C  | conforms | 5 | 5 |
| CLOSPEN6  | conforms | 4 | 4 |
| GRVAGE2   | conforms | 4 | 4 |
| INTCOMP1  | conforms | 5 | 5 |
| KYCSY206  | conforms | 4 | 4 |
| KYCSYNC3  | conforms | 4 | 4 |
| QTP18     | conforms | 4 | 4 |
| QTP19     | conforms | 4 | 4 |
| QTP20     | conforms | 4 | 4 |
| REFADJ1   | conforms | 4 | 4 |
| SANCBAT2  | conforms | 4 | 4 |
| T6P4C     | conforms | 4 | 4 |
| T6R4A     | conforms | 4 | 4 |
| TPPA04    | conforms | 4 | 4 |

None of the runs produced a proven finding. Some inputs could not be fed to the program and were not counted:
three-decimal percentages, amounts longer than the field, and working-day counts that would go negative.
KYCSYNC3 has a real day-number overflow after 2293. It only makes the program flag records as overdue early,
which the rule allows.
