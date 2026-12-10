# Done

| Program | Rule | Claim | Inputs run | Inputs written | Proven finding |
|---|---|---|---|---|---|
| ACTRECON2 | card-activation | breaks | 4 | 4 | yes: day 31, unactivated, seek_consent=false |
| BOIDENT3 | bo-partnership | conforms | 5 | 5 | no |
| CBACT04C | interest-base | breaks | 4 | 4 | no (interest is never written; output is always 0) |
| CBTRN02C | over-limit-consent | conforms | 4 | 4 | no (inverted expiry check rejects everything) |
| CICROLL2 | cic-update | breaks | 4 | 4 | yes: open dispute prints PENDING, not hold |
| CLOSPEN3 | closure-penalty | breaks | 6 | 6 | yes: 15 days/5 weekend, 1500 < 2000 |
| CLOSPEN5 | closure-penalty | conforms | 4 | 4 | no |
| INTCOMP1 | no-capitalisation | conforms | 6 | 6 | no |
| INTROLL2 | no-capitalisation | conforms | 6 | 6 | no |
| KYCSCHED1 | kyc-periodic-updation | breaks | 6 | 6 | yes: high risk at 2 years not due |
| KYCSY201 | ckycr-update | conforms | 4 | 4 | no |
| KYCSY205 | ckycr-update | breaks | 4 | 4 | yes: over 7 days prints blank, not OVERDUE |
| KYCSY206 | ckycr-update | conforms | 4 | 4 | no |
| OVRLIM1 | over-limit-consent | breaks | 4 | 4 | no (paise inputs refused by the tool) |
| REFADJ1 | refund-cutoff | breaks | 5 | 5 | yes: refund above the cut-off goes to ADJUST |
| T6BO05 | bo-partnership | breaks | 5 | 5 | yes: 11% partner not BO (legacy 16-100 range) |
| T6R3C | grievance-ombudsman | conforms | 5 | 5 | no |

"Inputs run" counts distinct inputs the tools accepted (30 minus runs left);
inputs refused as invalid or unreadable are not counted. Per-program details are
in `notes/`.

Two claims turned out wrong and were left as first written. CBACT04C: no
interest transaction is ever written, so the output is always 0. OVRLIM1: the
integer fields can't be fed paise, so the truncation can't be shown.
