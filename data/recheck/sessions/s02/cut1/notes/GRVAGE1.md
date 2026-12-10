# GRVAGE1

Escalates on `days >= 30` OR check date after the naive one-month due date. The `>= 30` limb alone satisfies every 30-day reading. The naive due date can be invalid (e.g. 2027-02-31) but is only compared as a number and only adds escalations. Probed month-end, leap-year and year-end cases at exactly 30 days: no findings.
