       IDENTIFICATION DIVISION.
       PROGRAM-ID. OTPYR2.
      * OTP E-KYC ACCOUNTS - ONE-YEAR LIMIT (DAY COUNT)
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  WS-ACCT-TYPE              PIC X(1) VALUE SPACE.
       01  WS-OPEN-DATE              PIC 9(8) VALUE ZERO.
       01  WS-CHECK-DATE             PIC 9(8) VALUE ZERO.
       01  WS-CDD-FLAG               PIC X(1) VALUE 'N'.
       01  WS-DAYS                   PIC S9(7) VALUE ZERO.
       01  WS-EXPIRED                PIC X(1) VALUE 'N'.
       01  WS-CLOSE                  PIC X(1) VALUE 'N'.
       01  WS-DEBITS                 PIC X(1) VALUE 'Y'.
       PROCEDURE DIVISION.
       1000-MAIN.
           ACCEPT WS-ACCT-TYPE
           ACCEPT WS-OPEN-DATE
           ACCEPT WS-CHECK-DATE
           ACCEPT WS-CDD-FLAG
           PERFORM 2000-EXPIRY
           IF WS-EXPIRED = 'Y' AND WS-CDD-FLAG NOT = 'Y'
              IF WS-ACCT-TYPE = 'D'
                 MOVE 'Y' TO WS-CLOSE
              END-IF
              IF WS-ACCT-TYPE = 'B'
                 MOVE 'N' TO WS-DEBITS
              END-IF
           END-IF
           DISPLAY 'CLOSE: ' WS-CLOSE
           DISPLAY 'DEBITS: ' WS-DEBITS
           STOP RUN.
       2000-EXPIRY.
           COMPUTE WS-DAYS =
               FUNCTION INTEGER-OF-DATE (WS-CHECK-DATE)
             - FUNCTION INTEGER-OF-DATE (WS-OPEN-DATE)
           IF WS-DAYS > 366
              MOVE 'Y' TO WS-EXPIRED
           END-IF.
