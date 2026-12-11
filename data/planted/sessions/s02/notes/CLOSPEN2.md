# CLOSPEN2

- Line 37 (the calendar-basis branch) cannot be reached: `WS-DAY-BASIS` is a constant `'W'` in WSDAYBAS and is never read in.
- The working-day figure leaves holidays out, so it is never below the rule's working-day floor. Lines 27-28 then raise it to 500 x the least calendar delay. CALDLYP gives the same result as the rulebook's `least_calendar_delay`.
- I tested long periods (365 and 9999 days) and holiday-heavy cases. No findings.
