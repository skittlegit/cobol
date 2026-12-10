# KYCSYNC3

- Due day = receipt + 7; overdue when today > due, i.e. elapsed > 7. That matches the "not counted" reading.
- Day numbers count from 2020-01-01 in PIC 9(5). Near day 99999 the due day can wrap to a small number, which only makes OVERDUE fire early; the rule allows that.
- No findings at the epoch, a leap February, a month end or near the top of the field.
