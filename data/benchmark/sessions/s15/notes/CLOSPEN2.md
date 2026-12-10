# CLOSPEN2
- WSDAYBAS sets basis 'W', so the penalty is 500 x (elapsed - weekend - 7): per working day of delay. The 2025 rule (and the 2024 one) counts per calendar day after the 7th working day.
- The two agree only when every weekend day falls before the 7th working day. Once a weekend falls after the deadline in every possible starting weekday, the program undercharges.
- Proven findings: (16, 4 wkend, 0 hol) -> 2500 vs >= 3500; (20, 6, 0) -> 3500 vs >= 4500; (9999, 2857, 0) -> 3,567,500 vs >= 4,994,500. prove only lists one finding per call; the other inputs in inputs/CLOSPEN2.json have the same defect.
- Line 29 (calendar basis) is unreachable: the basis comes from the copybook, not from an input.
