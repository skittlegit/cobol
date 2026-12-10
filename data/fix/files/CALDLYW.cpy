      * CALENDAR-DAY DELAY AFTER THE SEVENTH WORKING DAY (RBI CARD
      * DIRECTIONS 2025, PARA 19): THE FEWEST CALENDAR DAYS THE DAY
      * COUNTS ALLOW, OVER EVERY WEEKDAY THE PERIOD CAN START ON.
       01  CD-AREA.
           05  CD-ELAPSED            PIC 9(4) VALUE ZERO.
           05  CD-WEEKEND            PIC 9(4) VALUE ZERO.
           05  CD-HOLIDAY            PIC 9(4) VALUE ZERO.
           05  CD-DELAY              PIC 9(4) VALUE ZERO.
           05  CD-START              PIC 9(2) VALUE ZERO.
           05  CD-DAY                PIC 9(5) VALUE ZERO.
           05  CD-DOW                PIC 9(2) VALUE ZERO.
           05  CD-COUNT              PIC 9(5) VALUE ZERO.
           05  CD-SEVENTH            PIC 9(4) VALUE ZERO.
           05  CD-BEST               PIC 9(4) VALUE ZERO.
           05  CD-FOUND              PIC X VALUE 'N'.
