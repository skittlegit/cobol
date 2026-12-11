       IDENTIFICATION DIVISION.
       PROGRAM-ID. CHQVAL2.
      * CLEARING - STALE INSTRUMENT CHECK (DAY COUNT)
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-INSTR-DATE             PIC 9(8) VALUE ZERO.
       01  WS-PRES-DATE              PIC 9(8) VALUE ZERO.
       01  WS-AGE-DAYS               PIC S9(7) VALUE ZERO.
       01  WS-VALID-DAYS             PIC 9(3) VALUE 90.
       01  WS-PAY                    PIC X(1) VALUE 'N'.
       PROCEDURE DIVISION.
       1000-MAIN.
           ACCEPT WS-INSTR-DATE
           ACCEPT WS-PRES-DATE
           COMPUTE WS-AGE-DAYS =
               FUNCTION INTEGER-OF-DATE (WS-PRES-DATE)
             - FUNCTION INTEGER-OF-DATE (WS-INSTR-DATE)
           IF WS-AGE-DAYS > WS-VALID-DAYS
              MOVE 'N' TO WS-PAY
           ELSE
              MOVE 'Y' TO WS-PAY
           END-IF
           DISPLAY 'PAY: ' WS-PAY
           STOP RUN.
