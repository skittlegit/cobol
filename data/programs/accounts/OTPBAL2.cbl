       IDENTIFICATION DIVISION.
       PROGRAM-ID. OTPBAL2.
      * OTP E-KYC ACCOUNTS - BALANCE CAP (PRODUCT TABLE)
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-SAV-BAL                PIC 9(9)V99 VALUE ZERO.
       01  WS-TD-BAL                 PIC 9(9)V99 VALUE ZERO.
       01  WS-CDD-FLAG               PIC X(1) VALUE 'N'.
       01  WS-TOTAL                  PIC 9(10)V99 VALUE ZERO.
       01  WS-CAP                    PIC 9(9)V99 VALUE 200000.
       01  WS-STATUS                 PIC X(7) VALUE 'ACTIVE'.
       PROCEDURE DIVISION.
       1000-MAIN.
           ACCEPT WS-SAV-BAL
           ACCEPT WS-TD-BAL
           ACCEPT WS-CDD-FLAG
           PERFORM 2000-CHECK-CAP
           DISPLAY 'OTPBAL: ' WS-STATUS
           STOP RUN.
       2000-CHECK-CAP.
           COMPUTE WS-TOTAL = WS-SAV-BAL + WS-TD-BAL
           IF WS-TOTAL > WS-CAP AND WS-CDD-FLAG NOT = 'Y'
              MOVE 'CEASED' TO WS-STATUS
           ELSE
              MOVE 'ACTIVE' TO WS-STATUS
           END-IF.
