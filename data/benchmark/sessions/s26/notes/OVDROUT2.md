# OVDROUT2

- The registry (OVDREG2) lists all six OVDs correctly, but the VALID-OVD2 branch (lines 19-20) only adds to the counter and runs CONTINUE; nothing sets WS-ROUTE to 'NORMAL'. The route stays 'MANUAL' (its VALUE) for every document.
- Proven finding: passport -> accepted=false; the rule requires true. All six OVDs behave the same way.
- Non-OVDs (pan-card, ration-card, bank-statement) are routed MANUAL, which is correct.
