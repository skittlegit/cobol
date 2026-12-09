       IDENTIFICATION DIVISION.
       PROGRAM-ID. IDXRD.
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT ACCT-FILE ASSIGN TO ACCTFILE
                  ORGANIZATION IS INDEXED
                  ACCESS MODE  IS RANDOM
                  RECORD KEY   IS FD-ACCT-ID
                  ALTERNATE RECORD KEY IS FD-ACCT-GROUP WITH DUPLICATES
                  FILE STATUS  IS WS-ACCT-STAT.
           SELECT OUT-FILE ASSIGN TO OUTFILE
                  ORGANIZATION IS SEQUENTIAL.
       DATA DIVISION.
       FILE SECTION.
       FD  ACCT-FILE.
       01  FD-ACCT-REC.
           05  FD-ACCT-ID            PIC 9(5).
           05  FD-ACCT-GROUP         PIC X(3).
           05  FD-ACCT-BAL           PIC S9(5)V99 COMP-3.
           05  FD-ACCT-NAME          PIC X(10).
       FD  OUT-FILE.
       01  OUT-REC                   PIC X(20).
       WORKING-STORAGE SECTION.
       01  WS-ACCT-STAT              PIC XX.
       01  WS-ID                     PIC 9(5).
       PROCEDURE DIVISION.
       1000-MAIN.
           ACCEPT WS-ID
           OPEN INPUT ACCT-FILE OUTPUT OUT-FILE
           MOVE WS-ID TO FD-ACCT-ID
           READ ACCT-FILE
           IF WS-ACCT-STAT = '00'
              DISPLAY 'NAME=' FD-ACCT-NAME
              DISPLAY 'BAL=' FD-ACCT-BAL
              MOVE FD-ACCT-NAME TO OUT-REC
              WRITE OUT-REC
           ELSE
              DISPLAY 'STATUS=' WS-ACCT-STAT
           END-IF
           CLOSE ACCT-FILE OUT-FILE
           STOP RUN.
