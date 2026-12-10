# BOIDENT3

- Binding fixes entity type 'P' and passes max(capital, profit) into WS-OWN-PCT; P branch flags BO above 10.00. No findings.
- Lines 25-26 ('C' branch) and 33 (OTHER branch, a dead 15% test) cannot be reached through the binding: entity type is a constant.
