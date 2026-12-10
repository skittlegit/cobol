# OVDROUT2

- OVDREG2.cpy line 3: `88 VALID-OVD2 VALUES 'DLC' 'ADH' 'VTR' 'NRG' 'NPR'` leaves out 'PSP' (passport), even though PSP is the field's VALUE.
- Proven finding: passport -> MANUAL (accepted false); the rule requires true.
- The other five OVDs are accepted, and PAN, ration card and bank statement are rejected, as the rule requires.
