# TRNVAL1

- 3000-POST (line 28) is never performed. Line 17 is CONTINUE where `PERFORM 3000-POST` was presumably intended, so posted is always N.
- The over-limit rule only forbids posting, so no input can break it. This is a functional defect the rule can't see: valid transactions are never posted either.
- Line 28 can't be reached from any input.
- An input of 999999999.99 was refused because the string is too long for WS-PROJ-BAL. No findings.
