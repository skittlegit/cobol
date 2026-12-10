# BOIDENT3

- Binding fixes entity type 'P' and control 'N'. The P branch (lines 29-30) tests `> 10.00` but only does CONTINUE: WS-IS-BO stays 'N' for every input.
- Proven finding: capital 10.01%, profit 0 -> is_bo false, rule requires true.
- Lines 25, 26, 33 (C and OTHER branches) are unreachable under this binding (entity type is a constant), so no rule input can run them.
