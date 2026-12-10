# Done

"Ran" counts distinct inputs charged to the program's 30-input budget across
`run` and `prove`. "Wrote" counts the entries in `inputs/<PROGRAM>.json`.

| Program  | Rule                  | Claim    | Ran | Wrote | Result |
|----------|-----------------------|----------|-----|-------|--------|
| ACTIVAT1 | card-activation       | conforms | 8   | 8     | no findings |
| BOIDENT3 | bo-partnership        | conforms | 5   | 5     | no findings |
| CBACT04C | interest-base         | conforms | 4   | 4     | no findings (loop at line 188 never runs, so interest is 0) |
| CBTRN02C | over-limit-consent    | breaks   | 3   | 5     | over-limit posted without consent (line 372 inverted); finding reported, marked not proven because consent is assumed by the binding |
| CICROLL2 | cic-update            | breaks   | 3   | 5     | proven: always 'deferred' (88 VALUE 'N' vs flag 'Y') |
| CLOSPEN5 | closure-penalty       | breaks   | 5   | 5     | proven: penalty 0 where >= 1500 is due (line 27 inverted) |
| GRVAGE2  | grievance-ombudsman   | conforms | 5   | 4     | no findings |
| INTCOMP1 | no-capitalisation     | conforms | 2   | 2     | no findings (calc never performed, interest is 0) |
| KYCSY202 | ckycr-update          | conforms | 4   | 4     | no findings |
| KYCSY203 | ckycr-update          | breaks   | 3   | 5     | proven: day 8 not overdue (line 22 NOT) |
| KYCSY208 | ckycr-update          | conforms | 4   | 4     | no findings |
| OVDCHK1  | ovd-list              | breaks   | 4   | 4     | proven: Aadhaar possession proof rejected (OVDLIST.cpy line 5) |
| OVRLIM1  | over-limit-consent    | conforms | 4   | 4     | no findings (never posts anything) |
| REFADJ1  | refund-cutoff         | breaks   | 6   | 6     | proven: cut-off capped at 5001 (line 21) |
| REFADJ2  | refund-cutoff         | breaks   | 5   | 6     | proven: limit / .01 instead of x .01 (line 20) |
| SANCBAT2 | sanctions-screening   | breaks   | 4   | 4     | proven: UNSC feeds held, routing never performed (line 15) |
| T6P4D    | bo-partnership        | breaks   | 4   | 6     | proven: 15% threshold instead of 10% (line 28) |

Claims: 9 breaks, 8 conforms. Every breaks claim produced a finding in testing,
and none of the conforms claims did. Notes are in `notes/` for every program with
a finding or a defect worth recording.
