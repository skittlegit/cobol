# BOIDENT3

- Partnership branch (line 29) tests `WS-OWN-PCT < 10.00`, the reverse of "more than 10%".
- Proven finding: capital 10.01%, profit 0 -> is_bo=false; rule requires true.
- Lines 25-26 (company) and 33 (other) cannot run: the binding fixes entity type P, so no rule input reaches them.
