# T6R4E (PROGRAM-ID BOF3G7)
- Line 18 uses the old 15% threshold. Proven finding: capital 10.01 -> is_bo=false; the rule requires true. The same holds for any largest share in (10.00, 15.00], e.g. profit 15.00 and 12.50/12.50.
- At 15.01 and above the program flags correctly.
