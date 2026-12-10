# CLOSPEN5

Claim: breaks (lines 27-28).

The penalty paragraph computes `500 * WS-DELAY-DAYS` only when the delay is
negative (inverted comparison), i.e. before the deadline, storing the absolute
value in an unsigned field (a "penalty" for closing early). After the deadline
the penalty stays 0. Proven: 10 elapsed days with 2 weekend days, nothing
outstanding -> penalty 0.00, rule requires >= 500. It also counts elapsed
calendar days minus 7 rather than working days, and ignores outstanding dues
(the binding assumes 0). 5 runs.
