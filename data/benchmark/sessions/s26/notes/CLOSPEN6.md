# CLOSPEN6

- From the source: the binding passes working days (elapsed - weekend - holiday), and lines 26-28 charge 500 x (working days - 7). The current rule (para 19) charges per *calendar* day, so any delay that spans a weekend is undercharged. Example: 19 days with 4 weekend days. The only start day that fits is Monday, so the 7th working day is day 9 and the calendar delay is 10 days (>= 5000). The program's formula gives 8 x 500 = 4000.
- What the runs showed: every run printed TOTAL 0.00, even when line 27 (the COMPUTE) executed (19/4/0, 12/2/0, 26/6/0). With 9/2/0 and 8/2/0, line 27 did not run, as expected. So the total stays 0 even when the source says a penalty should be added. I could not tell from the source why the accumulated value is lost; the outputs are taken as observed.
- Proven finding: 19 elapsed days, 4 weekend days, 0 holidays, nothing outstanding -> penalty 0.00; the rule requires >= 5000.
