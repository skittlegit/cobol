# CLOSPEN5

Rule closure-penalty (per calendar day). The penalty is 500 x (elapsed - 6)
whenever elapsed > 6. The 7th working day falls on day 7 at the earliest, so
the required calendar delay is at most elapsed - 7. The program always meets the
floor and overpays by about one day, which is allowed. The flag is 'Y' despite
the "DISABLED" header; disabling it would print 0 and break the rule. The
9999-day case fits PIC 9(7)V99. No findings. Two inputs were rejected as not
valid for the rule (7 or 6 days with 0 weekend days cannot happen); 4 valid
inputs were run.
