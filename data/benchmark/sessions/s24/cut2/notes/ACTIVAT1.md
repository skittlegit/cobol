# ACTIVAT1

- The program has no CLOSE branch. When working days since consent was sought are more than 7 (line 27), it runs CONTINUE (line 28) and prints a blank action ("unmapped").
- The rule requires close=true once 7 working days have passed after consent was sought and refused (unless a renewed card has dues). This is proven at wd=8 with renewed=true and dues=0. The renewed=false case at wd=8 was not reported as new; the sweep probably already had it.
- The program cannot see consent_sought or consent, so it treats every unactivated card the same way.
- At day 30 the program prints WAIT. That is allowed under the "start day not counted" reading.
