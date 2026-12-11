       IDENTIFICATION DIVISION.
       PROGRAM-ID. CHQVAL3.
      * CLEARING - STALE INSTRUMENT CHECK (MONTH COUNT)
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-INSTR-DATE.
           05  WS-INSTR-YY           PIC 9(4) VALUE ZERO.
           05  WS-INSTR-MM           PIC 9(2) VALUE ZERO.
           05  WS-INSTR-DD           PIC 9(2) VALUE ZERO.
       01  WS-PRES-DATE.
           05  WS-PRES-YY            PIC 9(4) VALUE ZERO.
           05  WS-PRES-MM            PIC 9(2) VALUE ZERO.
           05  WS-PRES-DD            PIC 9(2) VALUE ZERO.
       01  WS-MONTHS                 PIC S9(5) VALUE ZERO.
       01  WS-PAY                    PIC X(1) VALUE 'N'.
       PROCEDURE DIVISION.
       1000-MAIN.
           ACCEPT WS-INSTR-DATE
           ACCEPT WS-PRES-DATE
           COMPUTE WS-MONTHS =
               (WS-PRES-YY - WS-INSTR-YY) * 12
             + WS-PRES-MM - WS-INSTR-MM
           IF WS-MONTHS > 3
              MOVE 'N' TO WS-PAY
           ELSE
              MOVE 'Y' TO WS-PAY
           END-IF
           DISPLAY 'PAY: ' WS-PAY
           STOP RUN.
