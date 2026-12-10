# KYCSYNC3

- `today > receipt + 7` means overdue only after 7 full days. The rule's "start day not counted" reading allows that, so no finding at the mark.
- Dates before the 2020-01-01 epoch would give negative day numbers in the unsigned 9(5) fields. The tool refuses them ("WS-RECEIPT-DAY is unsigned"), so that weakness can't be reached through the binding.
- If `receipt + 7` overflows near day 99999, the program only reports overdue *earlier*. That direction is always allowed.
