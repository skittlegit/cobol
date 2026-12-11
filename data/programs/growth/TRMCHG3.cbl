       IDENTIFICATION DIVISION.
       PROGRAM-ID. TRMCHG3.
      * CARD TERMS - CHANGED TERMS POSTING
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-NOTICE-DATE            PIC 9(8) VALUE ZERO.
       01  WS-TXN-DATE               PIC 9(8) VALUE ZERO.
       01  WS-TERMS-LIVE             PIC X(1) VALUE 'Y'.
       01  WS-TERMS                  PIC X(3) VALUE 'OLD'.
       PROCEDURE DIVISION.
       1000-MAIN.
           ACCEPT WS-NOTICE-DATE
           ACCEPT WS-TXN-DATE
           PERFORM 2000-WHICH-TERMS
           DISPLAY 'TERMS: ' WS-TERMS
           STOP RUN.
       2000-WHICH-TERMS.
           IF WS-TERMS-LIVE = 'Y'
              MOVE 'NEW' TO WS-TERMS
           ELSE
              MOVE 'OLD' TO WS-TERMS
           END-IF.
