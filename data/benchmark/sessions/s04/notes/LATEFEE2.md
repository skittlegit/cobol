# LATEFEE2

- Charge = 2.5% of outstanding only when days past due > 3, otherwise 0: within both counting readings.
- Total due is not read, so the charge cannot depend on it.
- A 999,999,999.99 outstanding (to test WS-CHARGE overflow) was refused as too long for the field. Overflow could only shrink a charge the rule allows anyway.
- No findings.
