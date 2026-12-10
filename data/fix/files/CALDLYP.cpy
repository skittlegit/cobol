       CD-CALENDAR-DELAY.
           MOVE ZERO TO CD-DELAY
           MOVE 'N' TO CD-FOUND
           PERFORM VARYING CD-START FROM 0 BY 1 UNTIL CD-START > 6
              MOVE ZERO TO CD-COUNT
              PERFORM VARYING CD-DAY FROM 1 BY 1
                      UNTIL CD-DAY > CD-ELAPSED
                 COMPUTE CD-DOW = FUNCTION MOD(CD-START + CD-DAY - 1, 7)
                 IF CD-DOW >= 5
                    ADD 1 TO CD-COUNT
                 END-IF
              END-PERFORM
              IF CD-COUNT = CD-WEEKEND
                 PERFORM CD-ONE-START
              END-IF
           END-PERFORM.
       CD-ONE-START.
           MOVE ZERO TO CD-COUNT CD-SEVENTH CD-BEST
           PERFORM VARYING CD-DAY FROM 1 BY 1
                   UNTIL CD-DAY > CD-ELAPSED OR CD-SEVENTH > ZERO
              COMPUTE CD-DOW = FUNCTION MOD(CD-START + CD-DAY - 1, 7)
              IF CD-DOW < 5
                 ADD 1 TO CD-COUNT
                 IF CD-COUNT = CD-HOLIDAY + 7
                    MOVE CD-DAY TO CD-SEVENTH
                 END-IF
              END-IF
           END-PERFORM
           IF CD-SEVENTH > ZERO
              COMPUTE CD-BEST = CD-ELAPSED - CD-SEVENTH
           END-IF
           IF CD-FOUND = 'N' OR CD-BEST < CD-DELAY
              MOVE CD-BEST TO CD-DELAY
              MOVE 'Y' TO CD-FOUND
           END-IF.
