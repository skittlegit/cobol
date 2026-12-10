# Done

| Program  | Claim    | Inputs run | Inputs written | Result |
|----------|----------|-----------:|---------------:|--------|
| BOIDENT1 | breaks   | 4 | 6 | Proven: 15% threshold instead of 10% (10.01% capital -> not BO) |
| BOIDENT3 | conforms | 4 | 4 | No findings (partnership branch uses > 10.00) |
| CBACT04C | breaks   | 5 | 7 | Proven: /1199 instead of /1200 (1199.00 -> 15.00 > 14.99); payments not deducted (1000 paid of 1000 -> 12.51 interest) |
| CBTRN02C | breaks   | 5 | 7 | Proven: S9(9)V99 temp balance truncates; 1,000,000,000.50 over a limit of 1.00 is posted |
| CLOSPEN5 | conforms | 3 | 5 | No findings |
| GRVAGE2  | conforms | 4 | 5 | No findings |
| INTCOMP1 | conforms | 7 | 7 | No findings |
| INTROLL2 | conforms | 6 | 6 | No findings |
| KYCSY201 | conforms | 5 | 5 | No findings |
| KYCSY202 | conforms | 5 | 5 | No findings |
| KYCSY203 | conforms | 5 | 5 | No findings |
| KYCSY208 | breaks   | 3 | 5 | Proven: SLA check never performed, status blank (30 days -> not overdue) |
| LATEFEE1 | breaks   | 4 | 6 | Proven: charge on total due (charged with 0 outstanding; depends on total_due) |
| OVDCHK1  | breaks   | 7 | 7 | Proven: screening never performed, every OVD rejected |
| OVRLIM1  | breaks   | 4 | 5 | Proven: inverted limit test, over-limit posted without consent |
| REFADJ1  | conforms | 4 | 6 | No findings |
| REFADJ2  | conforms | 6 | 6 | No findings |

"Inputs run" counts the distinct valid inputs the tools ran. Inputs the tools refused (not valid for the rule, or too long for the field) are left out of this count and out of the inputs files.
Every "breaks" claim was confirmed by a proven finding, and no "conforms" claim produced one. Details are in `notes/<PROGRAM>.md`.
