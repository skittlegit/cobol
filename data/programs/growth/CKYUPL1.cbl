       IDENTIFICATION DIVISION.
       PROGRAM-ID. CKYUPL1.
      * CKYCR NEW-ACCOUNT UPLOAD - DAILY AGEING
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-OPEN-DATE              PIC 9(8) VALUE ZERO.
       01  WS-RUN-DATE               PIC 9(8) VALUE ZERO.
       01  WS-UPLOADED               PIC X(1) VALUE 'N'.
       01  WS-AGE-DAYS               PIC S9(7) VALUE ZERO.
       01  WS-SLA-DAYS               PIC 9(3) VALUE 10.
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
               FUNCTION INTEGER-OF-DATE (WS-RUN-DATE)
             - FUNCTION INTEGER-OF-DATE (WS-OPEN-DATE)
           IF WS-UPLOADED = 'Y'
              MOVE 'DONE' TO WS-STATUS
           ELSE
              IF WS-AGE-DAYS > WS-SLA-DAYS
                 MOVE 'OVERDUE' TO WS-STATUS
              ELSE
                 MOVE 'PENDING' TO WS-STATUS
              END-IF
           END-IF.
