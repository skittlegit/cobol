# OVRLIM1

- Line 21 `PERFORM UNTIL NOT (WS-MORE-TRANSACTIONS NOT = 'Y')` means "until = 'Y'"; WS-MORE-TRANSACTIONS starts as 'Y', so the body never runs. Each run executes only lines 20, 21, 35 and prints no POSTED line (outputs {}).
- The rule only forbids posting over the limit without consent; a program that never posts cannot be proven to breach it. No findings, but the program processes no transactions at all: a functional defect worth fixing.
- Lines 22-48 cannot be reached by any rule input. The decision logic in them (lines 42-45) would be correct for whole amounts; PIC 9(7) fields can't hold paise (the harness refuses decimal amounts).
