# Done

| Program   | Claim    | Inputs run | Inputs written | Proven finding |
|-----------|----------|-----------:|---------------:|----------------|
| ACTIVAT1  | breaks   | 4 | 4 | yes: 8 working days after consent refused, card not closed (line 27 `> 8`) |
| ACTRECON2 | breaks   | 3 | 3 | yes: day 31, consent never sought (inverted test, lines 19/26) |
| BOIDENT2  | conforms | 5 | 5 | none |
| BOIDENT3  | breaks   | 5 | 5 | yes: partnership 10.01% not flagged (line 29 `< 10.00`) |
| CBACT04C  | conforms | 4 | 4 | none (line 214 inverted rate test makes interest always 0, under the ceiling) |
| CBTRN02C  | conforms | 5 | 5 | none (line 212 never posts anything, so never over the limit) |
| CLOSPEN5  | breaks   | 4 | 4 | yes: penalty module disabled, always 0 |
| CLOSPEN6  | breaks   | 7 | 7 | yes: 19 days / 4 weekend days -> 0.00 against >= 5000 |
| KYCSY204  | conforms | 3 | 3 | none (one more input refused: 10000 days does not fit PIC 9(4)) |
| KYCSY205  | breaks   | 3 | 3 | yes: SLA check never performed (line 18 CONTINUE) |
| KYCSY208  | conforms | 4 | 4 | none |
| KYCSYNC3  | conforms | 4 | 4 | none |
| OVDROUT2  | breaks   | 5 | 8 | yes: passport not accepted (line 20 never sets NORMAL) |
| OVRLIM1   | breaks   | 4 | 4 | yes: over limit without consent is posted (line 29 inverted) |
| REFADJ1   | conforms | 5 | 5 | none (one more input refused: limit string too long) |
| REFADJ2   | breaks   | 5 | 5 | yes: cutoff is max(1%, 5000) not min (line 21) |
| T6CL01    | breaks   | 4 | 4 | yes: 19 days / 4 weekend days -> 4000 against >= 5000 |

"Inputs run" is the number of distinct inputs the tools charged against each program's budget of 30. Notes are in `notes/<PROGRAM>.md`.
