# T6R3C

Rule grievance-ombudsman (30 days). The source's PROGRAM-ID is CMD8L4. The
calendar-month test (>= 1 whole month) would be too late in February (30 days
can pass before a calendar month does, e.g. 2027-01-31 to 2027-03-02). It never
matters, though, because WS-OMBUDSMAN-OPTION is initialised to 'Y' and nothing
sets it to 'N'. eligible is always true, which every reading allows. The flag
also ignores a satisfactory response, but the rule takes "no satisfactory
response" as given. 5 inputs run (1 more refused: 324 months doesn't fit
PIC 99). No findings.
