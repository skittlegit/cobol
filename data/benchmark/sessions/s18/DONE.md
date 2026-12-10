# Done

"Ran" counts distinct inputs the tools accepted and ran; inputs the tools
refused for not fitting a field are shown in brackets. "Wrote" is the size of
`inputs/<PROGRAM>.json`.

| Program   | Claim    | Ran      | Wrote | Proven finding? |
|-----------|----------|----------|-------|-----------------|
| ACTIVAT1  | conforms | 6        | 6     | no |
| BOIDENT2  | breaks   | 4        | 4     | yes: capital 0.00, profit 10.01 -> not BO |
| BOIDENT3  | breaks   | 4        | 4     | yes: capital 10.01 -> not BO (needs control Y) |
| CBACT04C  | conforms | 2        | 2     | no (loop never runs; interest 0) |
| CBTRN02C  | conforms | 2        | 2     | no (inverted expiry test rejects everything) |
| GRVAGE2   | conforms | 2 (+1)   | 2     | no |
| INTCOMP1  | conforms | 4 (+2)   | 4     | no |
| KYCSCHED1 | breaks   | 5        | 5     | yes: high risk, 3 years -> not due |
| KYCSY203  | conforms | 2 (+1)   | 2     | no |
| KYCSY204  | conforms | 3        | 3     | no |
| KYCSY206  | breaks   | 4        | 4     | yes: 8 days, not uploaded -> blank status |
| OVDCHK1   | conforms | 3        | 3     | no |
| OVDROUT2  | conforms | 3        | 3     | no |
| OVRLIM1   | breaks   | 5 (+4)   | 5     | no: claim not borne out, see notes/OVRLIM1.md |
| T6R4A     | breaks   | 4        | 4     | yes: capital 10.01 -> not BO (uses 15%) |
| TRNVAL1   | conforms | 2 (+1)   | 2     | no |
| UNSOLIC1  | conforms | 2 (+1)   | 2     | no |

The runner may run fewer copies than listed when two inputs reach the program
identically (e.g. BOIDENT3 reads only the larger of the two shares, and
KYCSY206 does not see `uploaded`).
