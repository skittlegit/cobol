       IDENTIFICATION DIVISION.
       PROGRAM-ID. MUT.
      * One site for each mutation operator: relations, AND/OR,
      * an 88 THRU range, an 88 value list, a constant flag,
      * COMPUTE, statements, PERFORM UNTIL and EVALUATE TRUE.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-DAYS            PIC 9(4) VALUE ZERO.
       01  WS-AMOUNT          PIC 9(5)V99 VALUE ZERO.
       01  WS-CODE            PIC X(3) VALUE SPACES.
           88  CODE-OK        VALUES 'PSP' 'DLC' 'VTR'.
       01  WS-SCORE           PIC 9(3) VALUE ZERO.
           88  SCORE-LOW      VALUE 0 THRU 49.
       01  WS-RUN-FLAG        PIC X VALUE 'Y'.
           88  RUN-ON         VALUE 'Y'.
       01  WS-LIMIT           PIC 9(2) VALUE 7.
       01  WS-RATE            PIC 9V99 VALUE 1.50.
       01  WS-PENALTY         PIC 9(7)V99 VALUE ZERO.
       01  WS-COUNT           PIC 9(2) VALUE ZERO.
       01  WS-RESULT          PIC X(6) VALUE SPACES.
       PROCEDURE DIVISION.
       1000-MAIN.
           ACCEPT WS-DAYS
           ACCEPT WS-AMOUNT
           ACCEPT WS-CODE
           ACCEPT WS-SCORE
           IF RUN-ON
              PERFORM 2000-PENALTY
           END-IF
           EVALUATE TRUE
              WHEN CODE-OK AND WS-AMOUNT >= 100
                 MOVE 'ACCEPT' TO WS-RESULT
              WHEN SCORE-LOW OR WS-DAYS = 0
                 MOVE 'REVIEW' TO WS-RESULT
              WHEN OTHER
                 MOVE 'REJECT' TO WS-RESULT
           END-EVALUATE
           PERFORM UNTIL WS-COUNT >= 3
              ADD 1 TO WS-COUNT
           END-PERFORM
           DISPLAY 'PENALTY: ' WS-PENALTY
           DISPLAY 'RESULT: ' WS-RESULT
           DISPLAY 'COUNT: ' WS-COUNT
           STOP RUN.
       2000-PENALTY.
           IF WS-DAYS > WS-LIMIT AND WS-AMOUNT NOT = 0
              COMPUTE WS-PENALTY = (WS-DAYS - WS-LIMIT) * 500
                 + WS-AMOUNT * WS-RATE / 100
           END-IF.
