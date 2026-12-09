       IDENTIFICATION DIVISION.
       PROGRAM-ID. DEADISO.
       PROCEDURE DIVISION.
       MAIN-PARA.
           DISPLAY 'MAIN'.
           GOBACK.
      * ISO-PARA is isolated: no PERFORM/GO TO/CALL into it, and MAIN-PARA's
      * GOBACK stops any fall-through, so it can never run.
       ISO-PARA.
           DISPLAY 'DEAD'.
           GOBACK.
