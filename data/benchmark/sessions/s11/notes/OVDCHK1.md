# OVDCHK1

- OVDLIST.cpy line 5: `88 ACCEPTED-OVD VALUES 'PSP' 'DLC' 'ADH' 'VTR' 'NPR'` is missing 'NRG' (NREGA job card).
- Proven: document nrega-job-card -> REJECT; rule requires accept for all six OVDs.
- Non-OVDs (PAN, ration card, bank statement) are rejected as required; utility bill (deemed OVD) rejected, which the rule allows.
