# CBTRN02C

- Over-limit test (line 407) posts only when limit > projected balance: correct, and stricter at equality.
- Defect: `WS-TEMP-BAL` (line 187) is S9(9)V99 while cycle credit/debit and limit are S9(10)V99. COMPUTE at 403 has no ON SIZE ERROR, so a projected balance >= 1,000,000,000.00 loses its leading digit.
- Proven: projected 1,000,000,000.50, limit 1.00, no consent -> posted.
- The sweep's largest projected balance was 250001, so it never reached the truncation.
- Runs used: 5 distinct inputs. Lines 496-523 (new TCATBAL record) and 551 (negative amount) depend on fixed data (existing TCATBAL row, fixed amount 1.00), not rule inputs.
