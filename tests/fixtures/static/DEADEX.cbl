       IDENTIFICATION DIVISION.
       PROGRAM-ID. DEADEX.
       PROCEDURE DIVISION.
       MAIN-PARA.
           PERFORM LIVE-PARA.
           GOBACK.
      * LIVE-PARA ends in GOBACK, so nothing falls into the
      * DEAD-A/DEAD-B cycle below.
       LIVE-PARA.
           DISPLAY 'LIVE'.
           GOBACK.
       DEAD-A.
           PERFORM DEAD-B.
           EXIT.
       DEAD-B.
           PERFORM DEAD-A.
           EXIT.
