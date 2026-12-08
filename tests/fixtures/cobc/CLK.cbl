       IDENTIFICATION DIVISION.
       PROGRAM-ID. CLK.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-D8     PIC 9(8).
       01 WS-D6     PIC 9(6).
       01 WS-T      PIC 9(8).
       01 WS-CD     PIC X(21).
       01 WS-B      PIC 9(2) COMP VALUE 99.
       01 WS-Q      PIC 9(3)V99.
       PROCEDURE DIVISION.
           ACCEPT WS-D8 FROM DATE YYYYMMDD
           ACCEPT WS-D6 FROM DATE
           ACCEPT WS-T FROM TIME
           MOVE FUNCTION CURRENT-DATE TO WS-CD
           DISPLAY "D8=" WS-D8
           DISPLAY "D6=" WS-D6
           DISPLAY "T=" WS-T
           DISPLAY "CD=" WS-CD
           ADD 1 TO WS-B
           DISPLAY "B=" WS-B
           COMPUTE WS-Q = 100 / 3 * 2.97
           DISPLAY "Q=" WS-Q
           STOP RUN.
