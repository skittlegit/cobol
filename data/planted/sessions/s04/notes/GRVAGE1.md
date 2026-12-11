# GRVAGE1

Rule: grievance-ombudsman, 2025 version (30 days, both countings). The program escalates when
days >= 30 OR the check date is past complaint date + 1 month (built naively, so 31 Jan gives 31 Feb,
which only compares as a number). The >= 30 limb alone meets every reading. No findings at
month-end, leap-day and year-end boundaries.
