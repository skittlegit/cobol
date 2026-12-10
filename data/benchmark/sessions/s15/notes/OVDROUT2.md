# OVDROUT2
- OVDREG2.cpy line 3: VALID-OVD2 omits 'VTR'. Proven finding: voter-id-ECI -> accepted=false; the rule requires true.
- Every other OVD is accepted. PAN, ration card and bank statement are routed MANUAL, which is correct. Utility bill routes MANUAL, which the rule allows.
