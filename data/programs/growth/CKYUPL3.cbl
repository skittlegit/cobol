       IDENTIFICATION DIVISION.
       PROGRAM-ID. CKYUPL3.
      * CKYCR NEW-ACCOUNT UPLOAD - MONTH-BASED AGEING
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-OPEN-DATE.
           05  WS-OPEN-YY            PIC 9(4) VALUE ZERO.
           05  WS-OPEN-MM            PIC 9(2) VALUE ZERO.
           05  WS-OPEN-DD            PIC 9(2) VALUE ZERO.
       01  WS-RUN-DATE.
           05  WS-RUN-YY             PIC 9(4) VALUE ZERO.
           05  WS-RUN-MM             PIC 9(2) VALUE ZERO.
           05  WS-RUN-DD             PIC 9(2) VALUE ZERO.
       01  WS-UPLOADED               PIC X(1) VALUE 'N'.
       01  WS-AGE-DAYS               PIC S9(7) VALUE ZERO.
       01  WS-STATUS                 PIC X(8) VALUE SPACES.
       PROCEDURE DIVISION.
       1000-MAIN.
           ACCEPT WS-OPEN-DATE
           ACCEPT WS-RUN-DATE
           ACCEPT WS-UPLOADED
           PERFORM 2000-AGE
           DISPLAY 'CKYCR: ' WS-STATUS
           STOP RUN.
       2000-AGE.
           COMPUTE WS-AGE-DAYS =
               ((WS-RUN-YY - WS-OPEN-YY) * 12
                + WS-RUN-MM - WS-OPEN-MM) * 30
             + WS-RUN-DD - WS-OPEN-DD
           IF WS-UPLOADED = 'Y'
              MOVE 'DONE' TO WS-STATUS
           ELSE
              IF WS-AGE-DAYS > 10
                 MOVE 'OVERDUE' TO WS-STATUS
              ELSE
                 MOVE 'PENDING' TO WS-STATUS
              END-IF
           END-IF.
