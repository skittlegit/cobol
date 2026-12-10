# BOIDENT3

- Binding fixes entity type 'P' and passes max(capital, profit) as WS-OWN-PCT. P branch flags at `>= 10.00` (line 29): over-inclusive at exactly 10%, which the rule allows.
- Lines 25-26 (company, > 10) and 33 (other, > 15, the old 2016 partnership threshold) cannot be reached through the binding, so no input can run them.
- All 5 inputs gave is_bo=true as required; no findings. Ran 5, wrote 5.
