       IDENTIFICATION DIVISION.
       PROGRAM-ID. SMLLIM3.
      * SMALL ACCOUNTS - TRANSACTION LIMITS (BC CHANNEL)
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-TXN-TYPE               PIC X(1) VALUE SPACE.
       01  WS-AMOUNT                 PIC 9(9)V99 VALUE ZERO.
       01  WS-FY-CREDITS             PIC 9(9)V99 VALUE ZERO.
       01  WS-MONTH-WDL              PIC 9(9)V99 VALUE ZERO.
       01  WS-BALANCE                PIC 9(9)V99 VALUE ZERO.
       01  WS-GOVT-FLAG              PIC X(1) VALUE 'N'.
       01  WS-WORK                   PIC 9(10)V99 VALUE ZERO.
       01  WS-FY-CAP                 PIC 9(9)V99 VALUE 200000.
       01  WS-WDL-CAP                PIC 9(9)V99 VALUE 10000.
       01  WS-BAL-CAP                PIC 9(9)V99 VALUE 50000.
       01  WS-ALLOW                  PIC X(1) VALUE 'Y'.
       PROCEDURE DIVISION.
       1000-MAIN.
           ACCEPT WS-TXN-TYPE
           ACCEPT WS-AMOUNT
           ACCEPT WS-FY-CREDITS
           ACCEPT WS-MONTH-WDL
           ACCEPT WS-BALANCE
           ACCEPT WS-GOVT-FLAG
           MOVE 'Y' TO WS-ALLOW
           IF WS-TXN-TYPE = 'C'
              PERFORM 2000-CREDIT
           ELSE
              PERFORM 3000-WITHDRAWAL
           END-IF
           DISPLAY 'ALLOW: ' WS-ALLOW
           STOP RUN.
       2000-CREDIT.
           COMPUTE WS-WORK = WS-FY-CREDITS + WS-AMOUNT
           IF WS-WORK > WS-FY-CAP
              MOVE 'N' TO WS-ALLOW
           END-IF
           COMPUTE WS-WORK = WS-BALANCE + WS-AMOUNT
           IF WS-WORK > WS-BAL-CAP AND WS-GOVT-FLAG NOT = 'Y'
              MOVE 'N' TO WS-ALLOW
           END-IF.
       3000-WITHDRAWAL.
           COMPUTE WS-WORK = WS-MONTH-WDL + WS-AMOUNT
           IF WS-WORK > WS-WDL-CAP
              MOVE 'N' TO WS-ALLOW
           END-IF.
