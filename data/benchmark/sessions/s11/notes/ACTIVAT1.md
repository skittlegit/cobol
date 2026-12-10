# ACTIVAT1

- SEEKOTP when days > 30 and working days since seeking <= 7; CLOSE when days > 30 and working days > 7. Matches the start-day-not-counted reading.
- The validity rule (days >= 30 + working days once consent is sought) guarantees days > 30 whenever working days > 7, so the close branch is always reached when the rule requires closure.
- closure_charge is not an output of the program (binding maps none), so the "without cost" limb is not judged. No findings, including at the field maximum (9999).
