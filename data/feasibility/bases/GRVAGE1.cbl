       IDENTIFICATION DIVISION.
       PROGRAM-ID. GRVAGE1.
      *----------------------------------------------------------------
      * GRIEVANCE AGEING - OMBUDSMAN ELIGIBILITY MARKER
      * ELIGIBLE WHEN MORE THAN 30 DAYS HAVE PASSED SINCE LODGEMENT
      * WITHOUT A SATISFACTORY RESPONSE (RBI CC/DC DIRECTIONS 2025
      * PARA 85).
      *----------------------------------------------------------------
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-COMPLAINT-DATE.
           05  WS-CMP-YYYY           PIC 9(4) VALUE ZERO.
           05  WS-CMP-MM             PIC 9(2) VALUE ZERO.
           05  WS-CMP-DD             PIC 9(2) VALUE ZERO.
       01  WS-CMP-NUM REDEFINES WS-COMPLAINT-DATE PIC 9(8).
       01  WS-CHECK-DATE.
           05  WS-CHK-YYYY           PIC 9(4) VALUE ZERO.
           05  WS-CHK-MM             PIC 9(2) VALUE ZERO.
           05  WS-CHK-DD             PIC 9(2) VALUE ZERO.
       01  WS-CHK-NUM REDEFINES WS-CHECK-DATE PIC 9(8).
       01  WS-DAY-NUMBERS.
           05  WS-CMP-DAYNO          PIC 9(7) VALUE ZERO.
           05  WS-CHK-DAYNO          PIC 9(7) VALUE ZERO.
           05  WS-ELAPSED            PIC S9(7) VALUE ZERO.
       01  WS-LIMITS.
           05  WS-RESPONSE-DAYS      PIC 9(3) VALUE 30.
       01  WS-FLAGS.
           05  WS-ESCALATE           PIC X(1) VALUE 'N'.
       PROCEDURE DIVISION.
       1000-MAIN.
           ACCEPT WS-COMPLAINT-DATE
           ACCEPT WS-CHECK-DATE
           PERFORM 2000-ELAPSED
           PERFORM 3000-COMPARE
           DISPLAY 'ESCALATE: ' WS-ESCALATE
           STOP RUN.
       2000-ELAPSED.
           COMPUTE WS-CMP-DAYNO =
                   FUNCTION INTEGER-OF-DATE (WS-CMP-NUM)
           COMPUTE WS-CHK-DAYNO =
                   FUNCTION INTEGER-OF-DATE (WS-CHK-NUM)
           COMPUTE WS-ELAPSED = WS-CHK-DAYNO - WS-CMP-DAYNO.
       3000-COMPARE.
           IF WS-ELAPSED > WS-RESPONSE-DAYS
              MOVE 'Y' TO WS-ESCALATE
           END-IF.
