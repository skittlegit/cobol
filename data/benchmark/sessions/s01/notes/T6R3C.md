# T6R3C

- The source's PROGRAM-ID is CMD8L4. It flags eligible once at least one whole calendar month has passed, with no satisfactory response bound to 'N'.
- The rule in force (since 2024-03-07) is 30 days only. Because no month is longer than 31 days, 31+ days always means at least one whole month, so the "start day not counted" reading always holds. Day 30 in a 31-day month breaks only the "counted" reading.
- I probed month ends after a 31st, February in a leap and a non-leap year, and 99 months (the PIC 99 ceiling). 100 months was refused as too many digits, so the overflow I suspected can't be reached.
- No findings. Ran 8 accepted inputs (1 refused), wrote 8.
