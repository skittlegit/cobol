# OVRLIM1

- My claim was "breaks": PIC 9(7) integer fields would drop paise, so a
  balance such as 5000.50 against a 5000.00 limit would post without consent.
- The tool refuses any amount with decimals for these fields ("holds 0
  decimals"), so that case cannot be run. On every input the tool accepts, the
  logic is correct: over the limit without consent gives posted N, and with
  consent it posts. No findings.
- In practice the claim looks wrong for what can be tested. The precision
  issue stays a design concern only if real upstream amounts carry paise.
