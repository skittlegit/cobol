       IDENTIFICATION DIVISION.
       PROGRAM-ID. DEADISO.
       PROCEDURE DIVISION.
       MAIN-PARA.
           DISPLAY 'MAIN'.
           GOBACK.
      * Nothing PERFORMs, GOes TO or CALLs ISO-PARA, and MAIN-PARA
      * ends in GOBACK, so it can never run.
       ISO-PARA.
           DISPLAY 'DEAD'.
           GOBACK.
