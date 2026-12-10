# CLOSPEN5 (closure-penalty)

- Line 27 is `IF WS-DELAY-DAYS < ZERO`, so the condition is inverted. A penalty is
  computed only when fewer than 7 days have elapsed: |500 x (elapsed - 7)|, since
  WS-PENALTY-AMT is unsigned. Every real delay gets 0.00.
- Proven: elapsed 14, weekends 4, holidays 0, nothing outstanding gives penalty
  0.00. The rule requires >= 1500 (3 calendar days past the 7th working day).
- The program also counts calendar days from the request, not working days, and
  ignores weekends and holidays. That's harmless only if the inverted test were fixed
  (it would then overpay, which is allowed).
