# KYCSY201

Rule ckycr-update (7 days, both countings). OVERDUE when days > 7 satisfies the
not-counted reading, and 0 days gives NEW (false), which is fine. Spans of
10,000 days or more would wrap PIC 9(4) to NEW/INSLA, but the tool refuses them
as unreadable. 9999 days gives OVERDUE. 4 inputs run (2 more refused), no
findings.
