# CBACT04C

`PERFORM UNTIL END-OF-FILE NOT = 'Y'` at line 188 is satisfied straight away
(END-OF-FILE starts 'N'), so the loop body never runs. No input can reach lines
189-220 or the interest computation. Runs confirm interest = 0, which is within
the rule's ceiling. The program is broken as an interest calculator, but it does
not break the interest-base rule, which only caps interest.
