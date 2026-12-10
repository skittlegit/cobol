# Done

"Ran" = distinct inputs the bench accepted and ran (refused inputs that did not fit a field are shown in brackets).
"Proven" = whether `prove` returned a finding from my inputs.

| Program   | Claim    | Ran        | Wrote | Proven | Note |
|-----------|----------|------------|-------|--------|------|
| ACTIVAT1  | breaks   | 5          | 7     | yes    | inverted consent-window test (l.27) |
| BOIDENT2  | conforms | 4          | 4     | no     | |
| BOIDENT3  | conforms | 4          | 4     | no     | C/OTHER branches unreachable via binding |
| CBACT04C  | breaks   | 9          | 9     | yes    | proven via inverted default-rate test (l.436) / negative rate; not the payments path I claimed |
| CBTRN02C  | breaks   | 4          | 6     | yes    | proven via inverted post/reject test (l.211); the overflow I claimed is masked |
| CICREP1   | breaks   | 4          | 5     | yes    | 2000-DECIDE never performed |
| KYCSCHED1 | breaks   | 6          | 6     | yes    | low-risk `<= 10` |
| KYCSY202  | conforms | 5 (+2 refused) | 6 | no     | |
| KYCSY205  | breaks   | 4          | 5     | yes    | `> 8` instead of `> 7` |
| KYCSY206  | conforms | 4          | 5     | no     | |
| KYCSYNC3  | conforms | 3          | 4     | no     | due day never computed; over-flags only (allowed); line 26 now run |
| OVDROUT2  | conforms | 10         | 10    | no     | |
| OVRLIM1   | breaks   | 5 (+3 refused) | 5 | no     | claimed paise truncation; bench refuses fractional input, so not shown |
| QTP18     | breaks   | 4          | 6     | yes    | old 15% threshold |
| REFADJ1   | conforms | 4 (+1 refused) | 6 | no     | |
| SANCBAT2  | conforms | 4          | 4     | no     | |
| TRNVAL1   | breaks   | 3 (+1 refused) | 5 | yes    | inverted limit test |

Notes are in `notes/` for ACTIVAT1, CBACT04C, CBTRN02C, KYCSYNC3, OVRLIM1.
