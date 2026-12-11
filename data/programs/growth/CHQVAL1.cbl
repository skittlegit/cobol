       IDENTIFICATION DIVISION.
       PROGRAM-ID. CHQVAL1.
      * CLEARING - STALE INSTRUMENT CHECK (3 CALENDAR MONTHS)
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-INSTR-DATE.
           05  WS-INSTR-YY           PIC 9(4) VALUE ZERO.
           05  WS-INSTR-MM           PIC 9(2) VALUE ZERO.
           05  WS-INSTR-DD           PIC 9(2) VALUE ZERO.
       01  WS-PRES-DATE              PIC 9(8) VALUE ZERO.
       01  WS-LAST-DATE.
           05  WS-LAST-YY            PIC 9(4) VALUE ZERO.
           05  WS-LAST-MM            PIC 9(2) VALUE ZERO.
           05  WS-LAST-DD            PIC 9(2) VALUE ZERO.
       01  WS-LAST-NUM REDEFINES WS-LAST-DATE PIC 9(8).
       01  WS-MONTH-IX               PIC 9(3) VALUE ZERO.
       01  WS-MONTH-END              PIC 9(2) VALUE ZERO.
       01  WS-PAY                    PIC X(1) VALUE 'N'.
       PROCEDURE DIVISION.
       1000-MAIN.
           ACCEPT WS-INSTR-DATE
           ACCEPT WS-PRES-DATE
           PERFORM 2000-LAST-DAY
           PERFORM 3000-DECIDE
           DISPLAY 'PAY: ' WS-PAY
           STOP RUN.
       2000-LAST-DAY.
           COMPUTE WS-MONTH-IX = WS-INSTR-MM + 2
           COMPUTE WS-LAST-YY = WS-INSTR-YY + WS-MONTH-IX / 12
           COMPUTE WS-LAST-MM = FUNCTION MOD (WS-MONTH-IX, 12) + 1
           EVALUATE WS-LAST-MM
              WHEN 4 WHEN 6 WHEN 9 WHEN 11
                 MOVE 30 TO WS-MONTH-END
              WHEN 2
                 IF FUNCTION MOD (WS-LAST-YY, 4) = 0
                    AND (FUNCTION MOD (WS-LAST-YY, 100) NOT = 0
                         OR FUNCTION MOD (WS-LAST-YY, 400) = 0)
                    MOVE 29 TO WS-MONTH-END
                 ELSE
                    MOVE 28 TO WS-MONTH-END
                 END-IF
              WHEN OTHER
                 MOVE 31 TO WS-MONTH-END
           END-EVALUATE
           IF WS-INSTR-DD > WS-MONTH-END
              MOVE WS-MONTH-END TO WS-LAST-DD
           ELSE
              MOVE WS-INSTR-DD TO WS-LAST-DD
           END-IF.
       3000-DECIDE.
           IF WS-PRES-DATE > WS-LAST-NUM
              MOVE 'N' TO WS-PAY
           ELSE
              MOVE 'Y' TO WS-PAY
           END-IF.
