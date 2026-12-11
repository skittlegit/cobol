# CLOSPEN1

Rule: closure-penalty (2025: per calendar day). The program computes a working-day penalty, then
raises it to 500 x the least calendar delay (CALDLYP, same algorithm as rules.least_calendar_delay).
Long periods (365, 9999 days) fit the fields (max 4,999,500 < 9,999,999.99). No findings.
