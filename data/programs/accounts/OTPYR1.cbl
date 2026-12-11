       IDENTIFICATION DIVISION.
       PROGRAM-ID. OTPYR1.
      * OTP E-KYC ACCOUNTS - ONE-YEAR LIMIT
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
       01  WS-AM-IN.
           05  WS-AM-YY              PIC 9(4) VALUE ZERO.
           05  WS-AM-MM              PIC 9(2) VALUE ZERO.
           05  WS-AM-DD              PIC 9(2) VALUE ZERO.
       01  WS-AM-OUT.
           05  WS-AO-YY              PIC 9(4) VALUE ZERO.
           05  WS-AO-MM              PIC 9(2) VALUE ZERO.
           05  WS-AO-DD              PIC 9(2) VALUE ZERO.
       01  WS-AO-NUM REDEFINES WS-AM-OUT PIC 9(8).
       01  WS-AM-N                   PIC 9(3) VALUE ZERO.
       01  WS-AM-IX                  PIC 9(4) VALUE ZERO.
       01  WS-AM-END                 PIC 9(2) VALUE ZERO.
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
           MOVE WS-OPEN-DATE TO WS-AM-IN
           MOVE 12 TO WS-AM-N
           PERFORM 9000-ADD-MONTHS
           IF WS-CHECK-DATE > WS-AO-NUM
              MOVE 'Y' TO WS-EXPIRED
           END-IF.
       9000-ADD-MONTHS.
           COMPUTE WS-AM-IX = WS-AM-MM - 1 + WS-AM-N
           COMPUTE WS-AO-YY = WS-AM-YY + WS-AM-IX / 12
           COMPUTE WS-AO-MM = FUNCTION MOD (WS-AM-IX, 12) + 1
           EVALUATE WS-AO-MM
              WHEN 4 WHEN 6 WHEN 9 WHEN 11
                 MOVE 30 TO WS-AM-END
              WHEN 2
                 IF FUNCTION MOD (WS-AO-YY, 4) = 0
                    AND (FUNCTION MOD (WS-AO-YY, 100) NOT = 0
                         OR FUNCTION MOD (WS-AO-YY, 400) = 0)
                    MOVE 29 TO WS-AM-END
                 ELSE
                    MOVE 28 TO WS-AM-END
                 END-IF
              WHEN OTHER
                 MOVE 31 TO WS-AM-END
           END-EVALUATE
           IF WS-AM-DD > WS-AM-END
              MOVE WS-AM-END TO WS-AO-DD
           ELSE
              MOVE WS-AM-DD TO WS-AO-DD
           END-IF.
