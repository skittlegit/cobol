# OVRLIM1

- Line 29 `IF WS-VALID NOT = 'Y'` posts exactly the transactions that 2000-VALIDATE-LIMIT rejected (over the limit, no consent) and holds back everything valid.
- Proven finding: balance 1 over a limit of 0 with no consent -> posted=true; the rule requires false. 5001/5000 and 9999999/250000 behave the same way.
- Fields are whole rupees (PIC 9(7)), so paise amounts don't fit; integer marks were used.
