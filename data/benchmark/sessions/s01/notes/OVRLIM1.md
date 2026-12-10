# OVRLIM1

- My claim (breaks: whole-rupee PIC 9(7) fields drop paise, so 5000.50 vs 5000.00 would post) could not be shown. The harness refuses any amount with decimals for these fields ("holds 0 decimals"), so those inputs never run. The 3 refused inputs are left out of the inputs file.
- With whole-rupee inputs the program blocks every over-limit transaction. 1500-LOAD-CONSENT never sets WS-CONSENT-ON-FILE (line 38 is CONTINUE), so even consented over-limit transactions are blocked. That over-blocks, which the rule allows.
- If real data carried paise, line 42 would let a sub-rupee overdraw through. That's worth fixing, but the rulebook can't prove it through this binding.
- No findings. Ran 4 accepted inputs (3 refused), wrote 4.
