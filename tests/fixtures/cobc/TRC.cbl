       IDENTIFICATION DIVISION.
       PROGRAM-ID. TRC.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-N                  PIC 9(3) VALUE ZERO.
       01  WS-OUT                PIC X(4) VALUE SPACES.
       PROCEDURE DIVISION.
       1000-MAIN.
           ACCEPT WS-N
           IF WS-N > 10
              PERFORM 2000-HIGH
           ELSE
              PERFORM 3000-LOW
           END-IF
           DISPLAY 'OUT=' WS-OUT
           STOP RUN.
       2000-HIGH.
           COPY TRCP.
       3000-LOW.
           MOVE 'LOW' TO WS-OUT.
