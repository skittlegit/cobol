WS-TEMP-BAL (line 187) is S9(9)V99 while the account fields are S9(10)V99. The COMPUTE at line 403 has no ON SIZE ERROR, so a projected balance >= 1,000,000,000.00 is truncated to its low 9 integer digits and the limit check at line 407 passes.
Proven: projected 1,000,000,001.00 against limit 5,000 is posted without consent. Projected 1,000,000,000.00 against limit 999,999,999.99 is posted too.
Below 1e9 the check (limit >= projected) matches the rule.
