       IDENTIFICATION DIVISION.
       PROGRAM-ID. STATIC.
      * Each part of static analysis has a case here: a paragraph
      * reached only by falling off a PERFORM range's end, a paragraph
      * behind a condition constants decide, a PERFORM THRU range,
      * control dependence through a guarded PERFORM, a group MOVE,
      * and a field that is read but used for nothing.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-DAYS            PIC 9(4) VALUE ZERO.
       01  WS-WAIVED          PIC X VALUE 'N'.
       01  WS-UNUSED          PIC 9(4) VALUE ZERO.
       01  WS-LIMIT           PIC 9(2) VALUE 7.
       01  WS-MODE            PIC X VALUE 'A'.
           88  MODE-OLD       VALUE 'O'.
       01  WS-OUT.
           05  WS-PENALTY     PIC 9(7) VALUE ZERO.
           05  WS-NOTE        PIC X(4) VALUE SPACES.
       01  WS-COPY            PIC X(11).
       PROCEDURE DIVISION.
       1000-MAIN.
           ACCEPT WS-DAYS
           ACCEPT WS-WAIVED
           ACCEPT WS-UNUSED
           IF WS-WAIVED = 'N'
              PERFORM 2000-PENALTY THRU 2100-ROUND
           END-IF
           IF MODE-OLD
              PERFORM 4000-OLD-RULE
           END-IF
           MOVE WS-OUT TO WS-COPY
           DISPLAY 'PENALTY: ' WS-PENALTY
           DISPLAY 'COPY: ' WS-COPY
           STOP RUN.
       2000-PENALTY.
           IF WS-DAYS > WS-LIMIT
              COMPUTE WS-PENALTY = (WS-DAYS - WS-LIMIT) * 500
           END-IF.
       2100-ROUND.
           CONTINUE.
       3000-NEVER.
           MOVE 1 TO WS-PENALTY.
       4000-OLD-RULE.
           MOVE 9 TO WS-PENALTY.
