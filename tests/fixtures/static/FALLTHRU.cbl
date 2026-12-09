       IDENTIFICATION DIVISION.
       PROGRAM-ID. FALLTHRU.
       PROCEDURE DIVISION.
       MAIN-PARA.
           DISPLAY 'MAIN'.
      * MAIN-PARA does not end in a transfer, so control falls
      * into NEXT-PARA though nothing PERFORMs or GOes TO it.
       NEXT-PARA.
           DISPLAY 'NEXT'.
           GOBACK.
