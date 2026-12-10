# SANCBAT2 (sanctions-screening)

- Line 15 is `CONTINUE`; 2000-ROUTE-FEED (lines 19-25) is never performed. The route
  keeps its VALUE 'HOLD' and the screened count stays 0 for every feed.
- Proven: the UNSC 1267/1989/2253 feed gives blocked = false; the rule requires true.
  The Taliban 1988 feed is the same.
- The registry copybook UNSCREG2 is correct (S67, S88). The defect is only the missing PERFORM.
